"""HTTP dengan retry (exponential backoff) untuk error sementara saja."""
import random
import time

import requests

RETRY_STATUS = {429, 500, 502, 503, 504}


def request_retry(method: str, url: str, attempts: int = 4, **kwargs) -> requests.Response:
    """Ulangi hanya untuk timeout, gangguan koneksi, dan status 429/5xx. Error 4xx lain tidak diulang."""
    kwargs.setdefault("timeout", 30)
    for i in range(attempts):
        last = i == attempts - 1
        try:
            r = requests.request(method, url, **kwargs)
            if r.status_code in RETRY_STATUS and not last:
                time.sleep(2 ** i + random.random())
                continue
            return r
        except (requests.Timeout, requests.ConnectionError):
            if last:
                raise
            time.sleep(2 ** i + random.random())
