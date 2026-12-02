
"""Tes webcam v2: model RF-DETR (weights.pt) jalan lokal, dengan inferensi di thread terpisah
supaya tampilan webcam tetap lancar walau deteksinya lambat di CPU.
 
Letakkan di folder "UAS ML", sejajar dengan folder "models".
Jalankan:  python tes_webcam.py     |     Tekan ESC untuk keluar.
"""
import threading
import time
 
import cv2
import supervision as sv
from rfdetr import RFDETRSmall
 
# Id kelas dari model mulai dari 1. Verifikasi dengan foto bonceng 3, berhelm, dan tanpa helm.
CLASS_NAMES = {1: "berbonceng-3", 2: "memakai-helm", 3: "tidak-menggunakan-helm"}
THRESHOLD = 0.6
 
model = RFDETRSmall(pretrain_weights="models/weights.pt", num_classes=3)
 
# Versi rfdetr baru mengganti nama optimize_for_inference() menjadi inference().
# Kalau gagal, otomatis pakai model biasa.
predictor = model
try:
    out = model.inference()
    predictor = out if out is not None else model
    print("Optimasi inferensi aktif.")
except Exception as e:
    print("Optimasi dilewati:", e)
 
lock = threading.Lock()
latest_frame = None   # frame terbaru dari webcam
latest_dets = None    # hasil deteksi terbaru
infer_ms = 0.0
running = True
 
 
def worker():
    """Ambil frame terbaru, prediksi, simpan hasilnya. Berjalan terus di latar belakang."""
    global latest_dets, infer_ms, predictor
    while running:
        with lock:
            frame = None if latest_frame is None else latest_frame.copy()
        if frame is None:
            time.sleep(0.01)
            continue
        t = time.time()
        try:
            dets = predictor.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=THRESHOLD)
        except Exception as e:
            if predictor is model:
                print("Prediksi gagal:", e)
                break
            print("Predictor teroptimasi gagal, pindah ke model biasa:", e)
            predictor = model
            continue
        with lock:
            latest_dets = dets
            infer_ms = (time.time() - t) * 1000
 
 
box_annotator = sv.BoxAnnotator()
label_annotator = sv.LabelAnnotator()
 
cap = cv2.VideoCapture(0)  # 0 = webcam laptop
threading.Thread(target=worker, daemon=True).start()
prev = time.time()
 
while True:
    ok, frame = cap.read()
    if not ok:
        print("Webcam tidak terbaca.")
        break
 
    with lock:
        latest_frame = frame
        dets = latest_dets
        ms = infer_ms
 
    if dets is not None and len(dets):
        labels = [
            f"{CLASS_NAMES.get(int(i), '?')} {c:.2f}"
            for i, c in zip(dets.class_id, dets.confidence)
        ]
        frame = box_annotator.annotate(frame, dets)
        frame = label_annotator.annotate(frame, dets, labels)
 
    now = time.time()
    disp_fps = 1 / max(now - prev, 1e-6)
    prev = now
    det_fps = 1000 / ms if ms else 0
    cv2.putText(frame, f"Tampilan {disp_fps:.0f} FPS | Deteksi {det_fps:.1f} FPS", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
 
    cv2.imshow("tes", frame)
    if cv2.waitKey(1) == 27:  # ESC
        break
 
running = False
cap.release()
cv2.destroyAllWindows()
 

