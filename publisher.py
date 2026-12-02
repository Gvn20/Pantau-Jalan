"""Upload ke Cloudinary dan posting ke Instagram Graph API (default: simulasi / dry run)."""
import hashlib
import os
import time

import config
import store
from net import request_retry


def can_post() -> tuple[bool, float]:
    """Batas posting per jam (sliding window). Return (boleh, detik_sampai_bisa_lagi)."""
    now = time.time()
    times = sorted(t for it in store.all_items().values() if (t := it.get("posted_at")) and now - t < 3600)
    if len(times) < config.MAX_POSTS_PER_HOUR:
        return True, 0.0
    return False, 3600 - (now - times[-config.MAX_POSTS_PER_HOUR])


def _sign(params: dict) -> str:
    s = "&".join(f"{k}={v}" for k, v in sorted(params.items())) + config.CLOUDINARY_API_SECRET
    return hashlib.sha1(s.encode()).hexdigest()


def upload_image(path: str) -> tuple[str, str]:
    params = {"timestamp": int(time.time()), "folder": "pelanggaran-bot"}
    with open(path, "rb") as f:
        data = f.read()
    r = request_retry(
        "POST", f"https://api.cloudinary.com/v1_1/{config.CLOUDINARY_CLOUD_NAME}/image/upload",
        data={**params, "api_key": config.CLOUDINARY_API_KEY, "signature": _sign(params)},
        files={"file": ("bukti.jpg", data)},
    )
    r.raise_for_status()
    j = r.json()
    return j["secure_url"], j["public_id"]


def delete_image(public_id: str) -> None:
    params = {"public_id": public_id, "timestamp": int(time.time())}
    request_retry(
        "POST", f"https://api.cloudinary.com/v1_1/{config.CLOUDINARY_CLOUD_NAME}/image/destroy",
        data={**params, "api_key": config.CLOUDINARY_API_KEY, "signature": _sign(params)},
    )


def _graph(path: str) -> str:
    return f"https://graph.facebook.com/{config.IG_API_VERSION}/{path}"


def _check(r, what: str) -> None:
    """Naikkan error dengan alasan asli dari Graph API (bukan hanya '400 Bad Request')."""
    if r.status_code >= 400:
        try:
            msg = r.json().get("error", {}).get("message", r.text)
        except ValueError:
            msg = r.text
        raise RuntimeError(f"{what} gagal ({r.status_code}): {msg}")


def publish_instagram(item_id: str, image_url: str, caption: str) -> str:
    token = config.IG_ACCESS_TOKEN
    r = request_retry("POST", _graph(f"{config.IG_USER_ID}/media"),
                      data={"image_url": image_url, "caption": caption, "access_token": token})
    _check(r, "Membuat media Instagram")
    creation_id = r.json()["id"]
    store.update(item_id, creation_id=creation_id)

    for _ in range(15):  # tunggu container siap
        s = request_retry("GET", _graph(creation_id),
                          params={"fields": "status_code", "access_token": token}).json()
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") == "ERROR":
            raise RuntimeError(f"Container Instagram error: {s}")
        time.sleep(2)

    # attempts=1: publish TIDAK diulang otomatis agar tidak pernah terposting dua kali
    p = request_retry("POST", _graph(f"{config.IG_USER_ID}/media_publish"), attempts=1,
                      data={"creation_id": creation_id, "access_token": token})
    _check(p, "Memublikasikan ke Instagram")
    return p.json()["id"]


def publish_item(item_id: str) -> str:
    item = store.get(item_id)
    if config.IG_DRY_RUN:
        print(f"[DRY RUN] Simulasi posting {item_id}:\n{item['caption']}\n")
        store.update(item_id, status="posted", posted_at=time.time(), media_id="dry-run")
        return "dry-run"
    url, public_id = upload_image(item["image_path"])
    store.update(item_id, image_url=url, public_id=public_id)
    media_id = publish_instagram(item_id, url, item["caption"])
    store.update(item_id, status="posted", posted_at=time.time(), media_id=media_id)
    try:
        delete_image(public_id)
    except Exception as e:
        print("[CLOUDINARY] Gagal menghapus gambar:", e)
    return media_id


def delete_local(item_id: str) -> None:
    item = store.get(item_id)
    if config.DELETE_EVIDENCE and item and item.get("image_path") and os.path.exists(item["image_path"]):
        os.remove(item["image_path"])
        store.update(item_id, image_path=None)

