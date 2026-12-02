"""Penyimpanan sederhana status laporan (JSON) yang aman dipakai banyak thread."""
import json
import os
import threading

import config

_lock = threading.Lock()
_FILE = os.path.join(config.EVIDENCE_DIR, "items.json")


def _load() -> dict:
    if os.path.exists(_FILE):
        with open(_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _dump(d: dict) -> None:
    with open(_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)


def save(item_id: str, data: dict) -> None:
    with _lock:
        d = _load()
        d[item_id] = data
        _dump(d)


def get(item_id: str) -> dict | None:
    with _lock:
        return _load().get(item_id)


def update(item_id: str, **fields) -> None:
    with _lock:
        d = _load()
        if item_id in d:
            d[item_id].update(fields)
            _dump(d)


def all_items() -> dict:
    with _lock:
        return _load()
