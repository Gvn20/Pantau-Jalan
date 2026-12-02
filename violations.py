"""Logika pelanggaran: tracking sederhana + ambang berturut-turut + cooldown + caption."""
from collections import deque
from datetime import datetime
from zoneinfo import ZoneInfo

import config


def _iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


class IouTracker:
    """Tracker IoU sederhana (cocok untuk deteksi ~4 FPS, tidak bergantung versi library)."""

    def __init__(self, iou_thr: float = 0.2, max_missing: int = 3):
        self.iou_thr = iou_thr
        self.max_missing = max_missing
        self.tracks: dict[int, dict] = {}
        self.next_id = 1

    def update(self, boxes, classes) -> list[int]:
        pairs = []
        for i, (b, c) in enumerate(zip(boxes, classes)):
            for tid, t in self.tracks.items():
                if t["cls"] == c:
                    iou = _iou(b, t["box"])
                    if iou >= self.iou_thr:
                        pairs.append((iou, i, tid))
        pairs.sort(reverse=True)
        ids: list = [None] * len(boxes)
        used_t = set()
        for _, i, tid in pairs:
            if ids[i] is None and tid not in used_t:
                ids[i] = tid
                used_t.add(tid)
        for i in range(len(boxes)):
            if ids[i] is None:
                ids[i] = self.next_id
                self.next_id += 1
        new_tracks = {ids[i]: {"box": boxes[i], "cls": classes[i], "missing": 0} for i in range(len(boxes))}
        for tid, t in self.tracks.items():
            if tid not in new_tracks and t["missing"] < self.max_missing:
                new_tracks[tid] = {**t, "missing": t["missing"] + 1}
        self.tracks = new_tracks
        return ids


class ViolationEngine:
    """Menentukan kapan sebuah pelanggaran layak dilaporkan."""

    def __init__(self):
        self.tracker = IouTracker()
        self.hits: dict[int, int] = {}
        self.alerted: set[int] = set()
        self.last_class_alert: dict[str, float] = {}
        self.notif_times: deque = deque()

    def update(self, dets, now: float) -> list[dict]:
        """Return daftar event baru: [{'class_name', 'box', 'conf', 'track_id'}]."""
        names = list(dets.data.get("class_name", []))
        sel = [
            i for i, (n, c) in enumerate(zip(names, dets.confidence))
            if n in config.VIOLATION_CLASSES and c >= config.VIOLATION_CONF
        ]
        ids = self.tracker.update([dets.xyxy[i] for i in sel], [names[i] for i in sel])
        seen = set(ids)
        for tid in list(self.hits):
            if tid not in seen:
                del self.hits[tid]  # tidak lagi terlihat -> hitungan berturut-turut direset

        while self.notif_times and now - self.notif_times[0] > 600:
            self.notif_times.popleft()

        events = []
        for tid, i in zip(ids, sel):
            self.hits[tid] = self.hits.get(tid, 0) + 1
            if self.hits[tid] < config.MIN_HITS or tid in self.alerted:
                continue
            cls = names[i]
            if now - self.last_class_alert.get(cls, -1e12) < config.COOLDOWN_SECONDS:
                continue
            if len(self.notif_times) + len(events) >= config.MAX_NOTIF_PER_10MIN:
                continue
            self.alerted.add(tid)
            events.append({"class_name": cls, "box": dets.xyxy[i], "conf": float(dets.confidence[i]), "track_id": tid})
        for e in events:
            self.last_class_alert[e["class_name"]] = now
        if events:
            self.notif_times.append(now)
        return events


def build_caption(class_names: list[str]) -> str:
    """Caption informatif: jenis pelanggaran, waktu, edukasi, disclaimer. Tanpa lokasi atau identitas."""
    names = sorted(set(class_names))
    violations = ", ".join(config.VIOLATION_CLASSES[n] for n in names)
    education = " ".join(config.VIOLATION_EDU[n] for n in names if n in config.VIOLATION_EDU)
    now = datetime.now(ZoneInfo(config.TIMEZONE)).strftime("%d-%m-%Y, %H:%M")
    return config.CAPTION_TEMPLATE.format(
        violations=violations, timestamp=now, education=education, hashtags=config.HASHTAGS
    )
