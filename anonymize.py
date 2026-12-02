"""Membuat gambar bukti dengan wajah dan plat nomor yang disamarkan."""
import math
import os

import cv2
import requests

import config

YUNET_URL = ("https://github.com/opencv/opencv_zoo/raw/main/models/"
             "face_detection_yunet/face_detection_yunet_2023mar.onnx")

_yunet = None
_yunet_failed = False
_haar = None
_haar_failed = False
_plate_predictor = None
_plate_failed = False


def _load_yunet():
    """Return detektor YuNet, atau None kalau tidak tersedia."""
    global _yunet, _yunet_failed
    if _yunet is None and not _yunet_failed:
        try:
            path = config.FACE_MODEL_PATH
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                print("[BLUR] Mengunduh model deteksi wajah YuNet (sekali saja)...")
                r = requests.get(YUNET_URL, timeout=60)
                r.raise_for_status()
                if len(r.content) < 10000:
                    raise RuntimeError("file model tidak valid")
                with open(path, "wb") as f:
                    f.write(r.content)
            _yunet = cv2.FaceDetectorYN.create(path, "", (320, 320), config.FACE_SCORE, 0.3, 5000)
        except Exception as e:
            _yunet_failed = True
            print(f"[BLUR] YuNet tidak tersedia ({e}). Unduh manual ke {config.FACE_MODEL_PATH} "
                  f"dari {YUNET_URL}. Sementara memakai Haar saja.")
    return _yunet


def _load_haar():
    global _haar, _haar_failed
    if _haar is None and not _haar_failed:
        try:
            _haar = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        except Exception as e:  # mis. OpenCV 5 memindahkan CascadeClassifier ke modul contrib
            _haar_failed = True
            print("[BLUR] Detektor Haar tidak tersedia:", e)
    return _haar


def detect_faces(img) -> list[tuple[int, int, int, int]]:
    """Gabungan hasil YuNet dan Haar: daftar (x, y, w, h)."""
    faces: list = []
    yn = _load_yunet()
    if yn is not None:
        h, w = img.shape[:2]
        yn.setInputSize((w, h))
        _, res = yn.detect(img)
        if res is not None:
            faces += [tuple(int(v) for v in f[:4]) for f in res]
    haar = _load_haar()
    if haar is not None:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces += [tuple(int(v) for v in f) for f in haar.detectMultiScale(gray, 1.1, 5, minSize=(24, 24))]

    h, w = img.shape[:2]
    if config.FACE_MAX_FRACTION:  # buang "wajah" raksasa (hampir pasti salah deteksi)
        kept = [f for f in faces if f[2] <= config.FACE_MAX_FRACTION * w and f[3] <= config.FACE_MAX_FRACTION * h]
    else:
        kept = faces
    msg = f"[BLUR] Wajah terdeteksi: {len(kept)}"
    if len(kept) != len(faces):
        msg += f" ({len(faces) - len(kept)} diabaikan karena terlalu besar, kemungkinan salah deteksi)"
    print(msg)
    return kept


def load_plate_detector() -> bool:
    """Muat model RF-DETR plat satu kali. False berarti blur fallback yang dipakai."""
    global _plate_predictor, _plate_failed
    if _plate_predictor is None and not _plate_failed:
        try:
            if not os.path.isfile(config.PLATE_WEIGHTS_PATH):
                raise FileNotFoundError(f"model tidak ditemukan: {config.PLATE_WEIGHTS_PATH}")
            from rfdetr import RFDETRSmall

            model = RFDETRSmall(
                pretrain_weights=config.PLATE_WEIGHTS_PATH,
                num_classes=config.PLATE_NUM_CLASSES,
            )
            _plate_predictor = model
            try:
                optimized = model.inference()
                if optimized is not None:
                    _plate_predictor = optimized
            except Exception as e:
                print("[PLAT] Optimasi inferensi dilewati:", e)
            print(f"[PLAT] Model plat siap: {config.PLATE_WEIGHTS_PATH}")
        except Exception as e:
            _plate_failed = True
            print(f"[PLAT] Model plat tidak bisa dimuat ({e}); memakai blur fallback pada area bawah pelanggar.")
    return _plate_predictor is not None


def detect_plates(img) -> list[tuple[int, int, int, int]]:
    """Deteksi plat dan kembalikan kotak (x, y, w, h) dalam koordinat frame."""
    global _plate_failed, _plate_predictor
    if not load_plate_detector():
        return []
    try:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        detections = _plate_predictor.predict(rgb, threshold=config.PLATE_THRESHOLD)
        boxes = []
        for x1, y1, x2, y2 in detections.xyxy:
            x1, y1, x2, y2 = (int(round(v)) for v in (x1, y1, x2, y2))
            if x2 > x1 and y2 > y1:
                boxes.append((x1, y1, x2 - x1, y2 - y1))
        print(f"[PLAT] Plat terdeteksi: {len(boxes)}")
        return boxes
    except Exception as e:
        _plate_failed = True
        _plate_predictor = None
        print(f"[PLAT] Inferensi gagal ({e}); memakai blur fallback pada area bawah pelanggar.")
        return []


def _faces_in_box(faces, box) -> int:
    x1, y1, x2, y2 = box
    return sum(1 for (fx, fy, fw, fh) in faces if x1 <= fx + fw / 2 <= x2 and y1 <= fy + fh / 2 <= y2)


def _blur(img, x1: int, y1: int, x2: int, y2: int) -> None:
    h, w = img.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
    roi = img[y1:y2, x1:x2]
    if roi.size == 0:
        return
    k = max(3, int(max(roi.shape[:2]) * config.BLUR_STRENGTH)) | 1  # kernel harus ganjil
    img[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (k, k), 0)


def _fit_instagram_ratio(img, lo: float = 0.8, hi: float = 1.91):
    """Instagram menolak foto dengan rasio di luar 4:5 sampai 1.91:1. Beri bingkai hitam (tanpa memotong isi)."""
    h, w = img.shape[:2]
    r = w / h
    if r < lo:
        pad = math.ceil(h * lo) - w
        return cv2.copyMakeBorder(img, 0, 0, pad // 2, pad - pad // 2, cv2.BORDER_CONSTANT, value=(0, 0, 0))
    if r > hi:
        pad = math.ceil(w / hi) - h
        return cv2.copyMakeBorder(img, pad // 2, pad - pad // 2, 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))
    return img


def _draw_violation_boxes(img, boxes, labels, classes) -> None:
    """Gambar kotak + label di sekitar pelanggar. Dipanggil setelah blur, jadi blur tidak tertimpa."""
    h, w = img.shape[:2]
    thick = max(2, round(w / 400))
    scale = max(0.5, w / 1100)
    for box, label, cls in zip(boxes, labels, classes):
        color = config.VIOLATION_BOX_COLORS.get(cls, (0, 0, 255))
        x1, y1 = max(0, int(box[0])), max(0, int(box[1]))
        x2, y2 = min(w - 1, int(box[2])), min(h - 1, int(box[3]))
        cv2.rectangle(img, (x1, y1), (x2, y2), color, thick)
        (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, max(1, thick - 1))
        ly = y1 - th - base - 4  # label di atas kotak; kalau tidak muat, di dalam kotak bagian atas
        if ly < 0:
            ly = y1
        lx = min(x1, max(0, w - tw - 8))
        cv2.rectangle(img, (lx, ly), (lx + tw + 8, ly + th + base + 4), color, -1)
        cv2.putText(img, label, (lx + 4, ly + th + 1), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255),
                    max(1, thick - 1), cv2.LINE_AA)


def make_evidence_image(frame, dets, focus_boxes, labels=None, classes=None):
    """Blur wajah dan plat nomor sebelum gambar bukti disimpan."""
    out = frame.copy()
    h, w = out.shape[:2]

    faces = detect_faces(frame)  # dideteksi pada frame asli, sebelum ada yang di-blur
    for (fx, fy, fw, fh) in faces:
        pad = int(0.25 * max(fw, fh))
        _blur(out, fx - pad, fy - pad, fx + fw + pad, fy + fh + pad)

    plate_boxes = detect_plates(frame)
    for (px, py, pw, ph) in plate_boxes:
        pad_x, pad_y = int(pw * config.PLATE_BLUR_PADDING), int(ph * config.PLATE_BLUR_PADDING)
        _blur(out, px - pad_x, py - pad_y, px + pw + pad_x, py + ph + pad_y)

    # Jika checkpoint/inferensi plat gagal, samarkan bagian bawah kotak pelanggar sebagai fallback.
    # Ini lebih aman daripada menyimpan bukti tanpa penyamaran plat sama sekali.
    if not plate_boxes:
        for box in focus_boxes:
            x1, y1 = max(0, int(box[0])), max(0, int(box[1]))
            x2, y2 = min(w, int(box[2])), min(h, int(box[3]))
            bh = y2 - y1
            if bh > 0:
                _blur(out, x1, y2 - int(bh * config.PLATE_FALLBACK_BOTTOM_FRACTION), x2, y2)

    # Cadangan per kotak: kalau jumlah wajah terdeteksi di dalam kotak kurang dari yang diharapkan
    # (mis. wajah tertutup helm), blur area kepala dari kotak itu. Mengutamakan privasi.
    expected = getattr(config, "EXPECTED_FACES", {"berbonceng-3": 3})
    group_fraction = getattr(config, "BLUR_GROUP_FRACTION", 0.35)
    names = list(dets.data.get("class_name", [""] * len(dets.xyxy)))
    for box, name in zip(dets.xyxy, names):
        x1, y1 = max(0, int(box[0])), max(0, int(box[1]))
        x2, y2 = min(w, int(box[2])), min(h, int(box[3]))
        need = expected.get(name, 1)
        if _faces_in_box(faces, (x1, y1, x2, y2)) >= need:
            continue
        bh = y2 - y1
        if need > 1:  # kotak kelompok (beberapa kepala): blur selebar kotak
            _blur(out, x1, y1, x2, y1 + int(bh * group_fraction))
        else:
            hw = int((x2 - x1) * config.BLUR_HEAD_WIDTH / 2)
            cx = (x1 + x2) // 2
            _blur(out, cx - hw, y1, cx + hw, y1 + int(bh * config.BLUR_HEAD_FRACTION))

    if config.DRAW_VIOLATION_BOXES and labels:  # tandai pelanggar (setelah blur, sebelum crop)
        _draw_violation_boxes(out, focus_boxes, labels, classes or [""] * len(labels))

    if config.CROP_TO_VIOLATOR:
        # crop ke area pelanggar setelah wajah dan plat disamarkan
        x1 = min(float(b[0]) for b in focus_boxes)
        y1 = min(float(b[1]) for b in focus_boxes)
        x2 = max(float(b[2]) for b in focus_boxes)
        y2 = max(float(b[3]) for b in focus_boxes)
        m = 0.15 * max(x2 - x1, y2 - y1)
        y2 = y1 + (1 - config.CROP_BOTTOM_CUT) * (y2 - y1)
        x1, y1 = max(0, int(x1 - m)), max(0, int(y1 - m))
        x2, y2 = min(w, int(x2 + m)), min(h, int(y2))
        out = out[y1:y2, x1:x2]

    ch, cw = out.shape[:2]
    if config.MAX_IMAGE_WIDTH and cw > config.MAX_IMAGE_WIDTH:
        out = cv2.resize(out, (config.MAX_IMAGE_WIDTH, int(ch * config.MAX_IMAGE_WIDTH / cw)))
    return _fit_instagram_ratio(out)
