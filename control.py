"""Kendali proses main.py dari dashboard: mulai, hentikan, status, log."""
import json
import os
import subprocess
import sys
import time

import config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def read_status() -> dict | None:
    try:
        with open(config.STATUS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _write_status(data: dict) -> None:
    tmp = config.STATUS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, config.STATUS_FILE)


def is_running() -> bool:
    """Berjalan kalau status diperbarui dalam beberapa detik terakhir (denyut dari main.py)."""
    st = read_status()
    if not st or st.get("state") == "berhenti":
        return False
    grace = 90 if st.get("state") == "memulai" else 6  # beri waktu saat impor dan memuat model
    return time.time() - st.get("updated_at", 0) < grace


def start(args: list[str], env_overrides: dict) -> int:
    if is_running():
        raise RuntimeError("Sistem sudah berjalan.")
    if os.path.exists(config.STOP_FILE):
        os.remove(config.STOP_FILE)
    env = {**os.environ, **{k: str(v) for k, v in env_overrides.items()},
           "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    log = open(config.LOG_FILE, "w", encoding="utf-8", buffering=1)
    proc = subprocess.Popen([sys.executable, "main.py", *args], cwd=BASE_DIR, env=env,
                            stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
    # tandai langsung sebagai "memulai" supaya tombol Mulai tidak bisa ditekan dua kali
    _write_status({"state": "memulai", "pid": proc.pid, "updated_at": time.time(),
                   "ig_dry_run": config.IG_DRY_RUN})
    return proc.pid


def stop(timeout: float = 12.0) -> bool:
    """Minta main.py berhenti dengan rapi lewat stop.flag; paksa matikan kalau tidak merespons."""
    st = read_status() or {}
    with open(config.STOP_FILE, "w") as f:
        f.write("stop")
    t0 = time.time()
    while time.time() - t0 < timeout:
        cur = read_status() or {}
        if cur.get("state") == "berhenti":
            return True
        time.sleep(0.5)
    pid = st.get("pid")
    if pid:  # paksa
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            os.kill(int(pid), 9)
        _write_status({"state": "berhenti", "pid": pid, "updated_at": time.time(),
                       "ig_dry_run": config.IG_DRY_RUN})
    return True


def tail_log(n: int = 40) -> str:
    try:
        with open(config.LOG_FILE, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-n:])
    except OSError:
        return ""
