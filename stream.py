"""Server video langsung (MJPEG) bawaan Python, tanpa library tambahan.

PERHATIAN: stream berisi frame MENTAH (belum di-blur) dan tanpa login. Secara bawaan hanya
bisa dibuka dari laptop sendiri (127.0.0.1). Buka ke jaringan hanya di jaringan tepercaya.
"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2


class LiveStream:
    def __init__(self, host: str, port: int):
        self.host, self.port = host, port
        self._jpeg = None
        self._lock = threading.Lock()
        self._httpd = None

    def update(self, frame_bgr) -> None:
        ok, buf = cv2.imencode(".jpg", frame_bgr, [cv2.IMWRITE_JPEG_QUALITY, 70])
        if ok:
            with self._lock:
                self._jpeg = buf.tobytes()

    def _latest(self):
        with self._lock:
            return self._jpeg

    def start(self) -> None:
        stream = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # diam
                pass

            def do_GET(self):
                if not self.path.startswith("/stream"):
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                last = None
                try:
                    while True:
                        jpg = stream._latest()
                        if jpg is not None and jpg is not last:
                            self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                             + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                            last = jpg
                        time.sleep(0.05)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self._httpd.daemon_threads = True
        threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
        print(f"[STREAM] Video langsung di http://{self.host}:{self.port}/stream")

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
