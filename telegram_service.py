"""Bot Telegram via HTTP API biasa (tanpa library tambahan): kirim foto + tombol, terima keputusan."""
import json
import threading
import time

import requests

import config
from net import request_retry


def _api(method: str) -> str:
    return f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{method}"


def check_bot() -> bool:
    """Cek token saat program mulai: cetak nama bot, atau penyebab kalau gagal."""
    try:
        data = requests.get(_api("getMe"), timeout=15).json()
    except Exception as e:
        print("[TELEGRAM] Tidak bisa menghubungi Telegram (cek koneksi internet):", e)
        return False
    if data.get("ok"):
        print(f"[TELEGRAM] Terhubung sebagai @{data['result']['username']}")
        return True
    print(f"[TELEGRAM] Token ditolak: {data.get('description')}. "
          "Cek TELEGRAM_BOT_TOKEN di .env (tanpa spasi atau tanda kutip, dan file sudah disimpan).")
    return False


def send_for_approval(item_id: str, image_path: str, caption: str) -> None:
    keyboard = {"inline_keyboard": [[
        {"text": "✅ Setujui & Posting", "callback_data": f"approve:{item_id}"},
        {"text": "❌ Tolak", "callback_data": f"reject:{item_id}"},
    ]]}
    with open(image_path, "rb") as f:
        photo = f.read()
    r = request_retry(
        "POST", _api("sendPhoto"),
        data={
            "chat_id": config.TELEGRAM_OPERATOR_CHAT_ID,
            "caption": ("Menunggu persetujuan. Setujui HANYA kalau wajah dan plat tidak terbaca.\n\n" + caption)[:1024],
            "reply_markup": json.dumps(keyboard),
        },
        files={"photo": ("bukti.jpg", photo)},
    )
    r.raise_for_status()


def edit_caption(chat_id: int, message_id: int, text: str) -> None:
    """Ganti caption pesan dan otomatis menghapus tombolnya."""
    try:
        request_retry("POST", _api("editMessageCaption"),
                      data={"chat_id": chat_id, "message_id": message_id, "caption": text[:1024]})
    except Exception as e:
        print("[TELEGRAM] Gagal mengedit pesan:", e)


def _answer(callback_id: str, text: str = "") -> None:
    try:
        requests.post(_api("answerCallbackQuery"), data={"callback_query_id": callback_id, "text": text}, timeout=10)
    except Exception:
        pass


def _handle(update: dict, on_decision) -> None:
    msg = update.get("message")
    if msg and str(msg.get("text", "")).startswith("/start"):
        cid = msg["chat"]["id"]
        print(f"[TELEGRAM] /start diterima dari chat ID {cid}")
        request_retry("POST", _api("sendMessage"),
                      data={"chat_id": cid, "text": f"Bot aktif. Chat ID kamu: {cid}"})
        return
    cq = update.get("callback_query")
    if not cq:
        return
    chat_id = cq["message"]["chat"]["id"]
    if chat_id != config.TELEGRAM_OPERATOR_CHAT_ID:  # hanya operator yang boleh
        _answer(cq["id"], "Tidak diizinkan.")
        return
    _answer(cq["id"])
    try:
        action, item_id = cq["data"].split(":", 1)
    except ValueError:
        return
    threading.Thread(target=on_decision, args=(action, item_id, chat_id, cq["message"]["message_id"]),
                     daemon=True).start()


def poll_loop(on_decision, stop: threading.Event) -> None:
    """Long polling: jalankan di thread sendiri."""
    offset = None
    while not stop.is_set():
        try:
            data = requests.post(_api("getUpdates"), timeout=40, json={
                "timeout": 25, "offset": offset, "allowed_updates": ["message", "callback_query"]}).json()
            if not data.get("ok"):
                print("[TELEGRAM] getUpdates gagal:", data.get("description"))
                time.sleep(5)
                continue
            for u in data["result"]:
                offset = u["update_id"] + 1
                _handle(u, on_decision)
        except Exception as e:
            print("[TELEGRAM] Polling error:", e)
            time.sleep(3)