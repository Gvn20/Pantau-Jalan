"""Sistem deteksi pelanggaran motor: kamera/HP/file -> RF-DETR lokal -> tracking -> blur -> Telegram -> Instagram.

Contoh:
  python main.py                       # sumber dari VIDEO_SOURCE di .env (webcam / stream HP)
  python main.py --video video1.mp4    # uji dengan file video
  python main.py --image foto.jpg      # analisis satu foto
  python main.py --video video1.mp4 --dry-run --no-window   # tanpa Telegram, tanpa jendela
"""
import argparse
import json
import os
import queue
import threading
import time
import traceback
import uuid
from collections import Counter

import cv2
import supervision as sv

import config
import publisher
import store
import telegram_service
from anonymize import load_plate_detector, make_evidence_image
from sources import FrameGrabber
from violations import ViolationEngine, build_caption

SEND_QUEUE: queue.Queue = queue.Queue()
SEND_TO_TELEGRAM = False
STOP = threading.Event()
STREAM = None  # LiveStream (opsional, untuk dashboard)
STATE = {"state": "memulai", "mode": "-", "source": "-", "connected": False, "detect_fps": 0.0,
         "telegram": False, "ig_dry_run": config.IG_DRY_RUN, "live_stream": config.LIVE_STREAM,
         "stream_port": config.LIVE_STREAM_PORT}


# ---------- Status untuk dashboard + permintaan berhenti ----------
def write_status() -> None:
    data = {**STATE, "pid": os.getpid(), "updated_at": time.time()}
    tmp = config.STATUS_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, config.STATUS_FILE)
    except OSError:
        pass  # file sedang dibaca dashboard, coba lagi di denyut berikutnya


def status_loop() -> None:
    while not STOP.is_set():
        write_status()
        STOP.wait(1.0)


def should_stop() -> bool:
    return os.path.exists(config.STOP_FILE)


# ---------- Event pelanggaran -> bukti -> Telegram ----------
def handle_events(frame, dets, events) -> None:
    item_id = uuid.uuid4().hex[:10]
    path = os.path.join(config.EVIDENCE_DIR, f"{item_id}.jpg")
    cv2.imwrite(path, make_evidence_image(
        frame, dets, [e["box"] for e in events],
        labels=[config.VIOLATION_CLASSES[e["class_name"]] for e in events],
        classes=[e["class_name"] for e in events]))
    classes = [e["class_name"] for e in events]
    caption = build_caption(classes)
    store.save(item_id, {
        "image_path": path, "caption": caption, "status": "pending",
        "violations": classes, "created_at": time.time(),
    })
    print(f"[EVENT] {', '.join(classes)} -> bukti {path}")
    if SEND_TO_TELEGRAM:
        SEND_QUEUE.put((item_id, path, caption))


def sender_loop() -> None:
    """Kirim ke Telegram di thread sendiri supaya inferensi tidak ikut tertahan."""
    while not STOP.is_set():
        try:
            item_id, path, caption = SEND_QUEUE.get(timeout=1)
        except queue.Empty:
            continue
        try:
            telegram_service.send_for_approval(item_id, path, caption)
        except Exception as e:
            print("[TELEGRAM] Gagal mengirim:", e)
            store.update(item_id, status="error", error=str(e))


def on_decision(action: str, item_id: str, chat_id: int, message_id: int) -> None:
    item = store.get(item_id)
    if not item or item.get("status") != "pending":
        telegram_service.edit_caption(chat_id, message_id, "Item sudah diproses atau tidak ditemukan.")
        return
    if action == "reject":
        store.update(item_id, status="rejected")
        publisher.delete_local(item_id)
        telegram_service.edit_caption(chat_id, message_id, "❌ Ditolak operator. Tidak diposting.")
        return
    ok, wait = publisher.can_post()
    if not ok:
        telegram_service.edit_caption(
            chat_id, message_id, f"⏳ Batas posting per jam tercapai. Coba lagi sekitar {int(wait // 60) + 1} menit lagi.\n\n"
                                  "(Item masih menunggu, tidak dikirim ulang otomatis.)")
        return
    telegram_service.edit_caption(chat_id, message_id, "⏳ Memposting...")
    try:
        media_id = publisher.publish_item(item_id)
        publisher.delete_local(item_id)
        label = "Simulasi posting berhasil (dry run)" if media_id == "dry-run" else f"Berhasil diposting (id: {media_id})"
        telegram_service.edit_caption(chat_id, message_id, f"✅ {label}.")
    except Exception as e:
        store.update(item_id, status="error", error=str(e))
        telegram_service.edit_caption(chat_id, message_id, f"⚠️ Gagal memposting: {e}")


def cleanup_loop() -> None:
    """Hapus item 'pending' yang terlalu lama tidak ditinjau."""
    while not STOP.wait(600):
        now = time.time()
        for item_id, it in store.all_items().items():
            if it.get("status") == "pending" and now - it.get("created_at", now) > config.PENDING_TTL_HOURS * 3600:
                store.update(item_id, status="expired")
                publisher.delete_local(item_id)


# ---------- Tampilan ----------
_box, _label = sv.BoxAnnotator(), sv.LabelAnnotator()


def draw(frame, dets, text: str):
    if dets is not None and len(dets):
        labels = [f"{n} {c:.2f}" for n, c in zip(dets.data["class_name"], dets.confidence)]
        frame = _label.annotate(_box.annotate(frame, dets), dets, labels)
    cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    return frame


# ---------- Mode live (webcam / stream HP / RTSP) ----------
def run_live(detector, engine, show: bool) -> None:
    grabber = FrameGrabber(config.VIDEO_SOURCE)
    grabber.start()
    lock = threading.Lock()
    state = {"dets": None, "ms": 0.0, "t": 0.0}
    STATE.update(state="berjalan", mode="live", source=str(config.VIDEO_SOURCE))

    def worker() -> None:
        last_seq = -1
        while not STOP.is_set():
            seq, frame = grabber.latest()
            if frame is None or seq == last_seq:
                time.sleep(0.01)
                continue
            last_seq = seq
            try:
                t = time.time()
                dets = detector.predict(frame)
                events = engine.update(dets, time.time())
                if events:
                    handle_events(frame, dets, events)
                with lock:
                    state["dets"], state["ms"], state["t"] = dets, (time.time() - t) * 1000, t
            except Exception:
                traceback.print_exc()
                time.sleep(1)

    threading.Thread(target=worker, daemon=True).start()
    prev = last_stream = time.time()
    try:
        while not should_stop():
            _, frame = grabber.latest()
            STATE["connected"] = frame is not None
            if frame is None:
                time.sleep(0.05)
                if show and cv2.waitKey(1) == 27:
                    break
                continue
            with lock:
                dets, ms, t_det = state["dets"], state["ms"], state["t"]
            now = time.time()
            if dets is not None and now - t_det > config.BOX_MAX_AGE_SECONDS:
                dets = None  # hasil deteksi sudah basi: jangan digambar supaya tidak jadi "bayangan"
            fps = 1 / max(now - prev, 1e-6)
            prev = now
            det_fps = 1000 / ms if ms else 0.0
            STATE["detect_fps"] = round(det_fps, 1)
            text = f"Tampilan {fps:.0f} FPS | Deteksi {det_fps:.1f} FPS"
            if STREAM is not None and now - last_stream >= 0.1:
                STREAM.update(draw(frame.copy(), dets, text))
                last_stream = now
            if show:
                cv2.imshow("Deteksi pelanggaran (ESC = keluar)", draw(frame, dets, text))
                if cv2.waitKey(1) == 27:
                    break
            else:
                time.sleep(0.08 if STREAM is not None else 0.2)
    except KeyboardInterrupt:
        pass
    finally:
        STOP.set()
        grabber.stop()
        if show:
            cv2.destroyAllWindows()


# ---------- Mode file video ----------
def run_file(detector, engine, path: str, show: bool) -> None:
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print(f"File video tidak bisa dibuka: {path}")
        return
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    STATE.update(state="memproses video", mode="file", source=str(path), connected=True)
    idx = processed = 0
    counts: Counter = Counter()
    t0 = time.time()
    while not should_stop():
        ok, frame = cap.read()
        if not ok:
            break
        if idx % config.FILE_SAMPLE_EVERY == 0:
            dets = detector.predict(frame)
            events = engine.update(dets, idx / fps)  # jam virtual = waktu dalam video
            if events:
                handle_events(frame, dets, events)
                counts.update(e["class_name"] for e in events)
            processed += 1
            STATE["detect_fps"] = round(processed / max(time.time() - t0, 1e-6), 1)
            if STREAM is not None:
                STREAM.update(draw(frame.copy(), dets, f"frame {idx}"))
            if show:
                cv2.imshow("Uji file video (ESC = keluar)", draw(frame, dets, f"frame {idx}"))
                if cv2.waitKey(1) == 27:
                    break
        idx += 1
    cap.release()
    if show:
        cv2.destroyAllWindows()
    print(f"\nSelesai: {idx} frame dibaca, {processed} diproses dalam {time.time() - t0:.0f} dtk.")
    print("Pelanggaran dilaporkan:", dict(counts) or "tidak ada")


# ---------- Mode foto ----------
def run_image(detector, path: str) -> bool:
    """Analisis satu foto dan kirim temuan yang lolos confidence ke alur bukti/review."""
    frame = cv2.imread(path)
    if frame is None:
        print(f"Foto tidak bisa dibuka: {path}")
        return False

    STATE.update(state="memproses foto", mode="image", source=str(path), connected=True,
                 detect_fps=0.0, live_stream=False)
    dets = detector.predict(frame)
    names = list(dets.data.get("class_name", []))
    events = [
        {"class_name": name, "box": dets.xyxy[i], "conf": float(dets.confidence[i]), "track_id": i}
        for i, (name, conf) in enumerate(zip(names, dets.confidence))
        if name in config.VIOLATION_CLASSES and conf >= config.VIOLATION_CONF
    ]

    if not events:
        print("[FOTO] Tidak ada potensi pelanggaran di atas ambang confidence.")
        return False

    handle_events(frame, dets, events)
    print(f"[FOTO] {len(events)} objek potensi pelanggaran dikirim ke alur bukti/review.")
    if STREAM is not None:
        STREAM.update(draw(frame.copy(), dets, "Analisis foto selesai"))
    return True


def main(argv=None) -> None:
    global SEND_TO_TELEGRAM, STREAM
    if os.path.exists(config.STOP_FILE):
        os.remove(config.STOP_FILE)
    threading.Thread(target=status_loop, daemon=True).start()  # denyut status untuk dashboard
    ap = argparse.ArgumentParser()
    input_group = ap.add_mutually_exclusive_group()
    input_group.add_argument("--video", help="path file video untuk uji offline")
    input_group.add_argument("--image", help="path foto untuk analisis satu kali")
    ap.add_argument("--dry-run", action="store_true", help="jangan kirim ke Telegram (bukti hanya disimpan lokal)")
    ap.add_argument("--no-window", action="store_true", help="tanpa jendela tampilan")
    args = ap.parse_args(argv)
    show = config.SHOW_WINDOW and not args.no_window

    STATE["state"] = "memuat model"
    from detector import Detector  # impor di sini agar modul lain bisa diuji tanpa torch
    detector = Detector()
    plate_ready = load_plate_detector()
    engine = ViolationEngine()
    STATE.update(device=getattr(detector, "device", "-"), device_name=getattr(detector, "device_name", ""),
                 plate_blur=plate_ready)
    if config.LIVE_STREAM and not args.image:
        from stream import LiveStream
        STREAM = LiveStream(config.LIVE_STREAM_HOST, config.LIVE_STREAM_PORT)
        try:
            STREAM.start()
        except OSError as e:
            print("[STREAM] Gagal memulai (port dipakai?):", e)
            STREAM = None
            STATE["live_stream"] = False

    if config.TELEGRAM_BOT_TOKEN and not args.dry_run:
        if telegram_service.check_bot():
            threading.Thread(target=telegram_service.poll_loop, args=(on_decision, STOP), daemon=True).start()
            if config.TELEGRAM_OPERATOR_CHAT_ID:
                SEND_TO_TELEGRAM = True
                threading.Thread(target=sender_loop, daemon=True).start()
            else:
                print("[TELEGRAM] TELEGRAM_OPERATOR_CHAT_ID belum diisi. Kirim /start ke bot untuk melihat chat ID-mu, "
                      "lalu isi di .env. Sementara ini bukti hanya disimpan lokal.")
        else:
            print("[TELEGRAM] Dinonaktifkan karena bot tidak bisa dihubungi. Bukti hanya disimpan di folder evidence/.")
    else:
        print("[TELEGRAM] Nonaktif (tanpa token atau mode --dry-run). Bukti hanya disimpan di folder evidence/.")
    threading.Thread(target=cleanup_loop, daemon=True).start()
    STATE["telegram"] = SEND_TO_TELEGRAM
    print(f"[IG] Mode {'SIMULASI (dry run)' if config.IG_DRY_RUN else 'POSTING NYATA'}")

    try:
        image_has_events = False
        if args.image:
            image_has_events = run_image(detector, args.image)
        elif args.video:
            run_file(detector, engine, args.video, show)
        if args.image or args.video:
            needs_telegram_decision = args.video or image_has_events
            if SEND_TO_TELEGRAM and needs_telegram_decision and not should_stop():
                STATE["state"] = "menunggu keputusan Telegram"
                print("[TELEGRAM] Input selesai. Program tetap berjalan agar tombol di Telegram berfungsi. "
                      "Tekan Ctrl+C (atau tombol Berhenti di dashboard) untuk keluar.")
                try:
                    while not should_stop():
                        time.sleep(1)
                except KeyboardInterrupt:
                    pass
        else:
            run_live(detector, engine, show)
    finally:
        STOP.set()
        if STREAM is not None:
            STREAM.stop()
        STATE.update(state="berhenti", connected=False)
        write_status()  # status akhir: dashboard tahu sistem sudah berhenti


if __name__ == "__main__":
    main()
