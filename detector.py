"""Pembungkus model RF-DETR (bobot hasil training Roboflow) yang berjalan lokal."""
import cv2
import numpy as np

import config


class Detector:
    def __init__(self):
        from rfdetr import RFDETRSmall  # impor di sini supaya modul lain bisa diuji tanpa torch

        self.model = RFDETRSmall(pretrain_weights=config.WEIGHTS_PATH, num_classes=config.NUM_CLASSES)
        self.predictor = self.model
        try:  # versi rfdetr baru: optimize_for_inference() diganti nama menjadi inference()
            out = self.model.inference()
            self.predictor = out if out is not None else self.model
            print("[MODEL] Optimasi inferensi aktif.")
        except Exception as e:
            print("[MODEL] Optimasi dilewati:", e)

    def predict(self, frame_bgr):
        """Return sv.Detections dengan data['class_name'] terisi."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        try:
            dets = self.predictor.predict(rgb, threshold=config.THRESHOLD)
        except Exception as e:
            if self.predictor is self.model:
                raise
            print("[MODEL] Predictor teroptimasi gagal, pindah ke model biasa:", e)
            self.predictor = self.model
            dets = self.predictor.predict(rgb, threshold=config.THRESHOLD)
        dets.data["class_name"] = np.array(
            [config.CLASS_NAMES.get(int(i), str(int(i))) for i in dets.class_id], dtype=object
        )
        return dets
