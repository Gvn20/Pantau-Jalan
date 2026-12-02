"""Pengambil frame dari webcam / stream HP / RTSP, dengan reconnect otomatis."""
import threading
import time

import cv2


class FrameGrabber(threading.Thread):
    """Membaca frame terus-menerus di thread sendiri dan hanya menyimpan yang TERBARU.

    Ini mencegah lag pada stream jaringan (buffer OpenCV menumpuk frame lama
    kalau pemrosesan lebih lambat dari kamera).
    """

    def __init__(self, source):
        super().__init__(daemon=True)
        self.source = source
        self._lock = threading.Lock()
        self._frame = None
        self._seq = 0
        self.stop_flag = threading.Event()

    def run(self) -> None:
        cap = None
        backoff = 1.0
        while not self.stop_flag.is_set():
            if cap is None or not cap.isOpened():
                cap = cv2.VideoCapture(self.source)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                if not cap.isOpened():
                    print(f"[SUMBER] Gagal membuka {self.source}, coba lagi dalam {backoff:.0f} dtk...")
                    time.sleep(backoff)
                    backoff = min(backoff * 2, 15)
                    continue
                print(f"[SUMBER] Terhubung ke {self.source}")
                backoff = 1.0
            ok, frame = cap.read()
            if not ok:
                print("[SUMBER] Frame tidak terbaca, mencoba menyambung ulang...")
                cap.release()
                cap = None
                time.sleep(1)
                continue
            with self._lock:
                self._frame = frame
                self._seq += 1
        if cap is not None:
            cap.release()

    def latest(self):
        """Return (nomor_urut, frame_terbaru atau None)."""
        with self._lock:
            return self._seq, (None if self._frame is None else self._frame.copy())

    def stop(self) -> None:
        self.stop_flag.set()
