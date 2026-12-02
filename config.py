"""Semua pengaturan sistem. Nilai sensitif dan yang sering berubah dibaca dari file .env."""
import os

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "ya")


def _source(v: str):
    v = v.strip()
    return int(v) if v.isdigit() else v


# ====== SUMBER VIDEO ======
# 0 = webcam laptop | http://IP-HP:8080/video (IP Webcam) | rtsp://... | path file video (mis. video1.mp4)
VIDEO_SOURCE = _source(os.getenv("VIDEO_SOURCE", "0"))
SHOW_WINDOW = _bool("SHOW_WINDOW", "true")
FILE_SAMPLE_EVERY = int(os.getenv("FILE_SAMPLE_EVERY", "7"))  # khusus file video: proses 1 dari tiap N frame

# ====== MODEL ======
WEIGHTS_PATH = os.getenv("WEIGHTS_PATH", "models/weights.pt")
NUM_CLASSES = 3
# Id dari model mulai dari 1. Verifikasi dengan foto bonceng 3, berhelm, dan tanpa helm.
CLASS_NAMES = {1: "berbonceng-3", 2: "memakai-helm", 3: "tidak-menggunakan-helm"}
THRESHOLD = float(os.getenv("THRESHOLD", "0.5"))  # batas confidence untuk model

# Model plat nomor terpisah dari model pelanggaran. plat.pt adalah checkpoint RF-DETR
# hasil training satu kelas (plat nomor).
PLATE_WEIGHTS_PATH = os.getenv("PLATE_WEIGHTS_PATH", "models/plat.pt")
PLATE_NUM_CLASSES = int(os.getenv("PLATE_NUM_CLASSES", "1"))
PLATE_THRESHOLD = float(os.getenv("PLATE_THRESHOLD", "0.35"))

# ====== LOGIKA PELANGGARAN ======
VIOLATION_CLASSES = {
    "berbonceng-3": "Berboncengan 3 orang",
    "tidak-menggunakan-helm": "Tidak memakai helm",
}
VIOLATION_EDU = {
    "berbonceng-3": "Motor dirancang untuk maksimal dua orang (pengemudi dan satu penumpang). "
                    "Berboncengan lebih dari itu membahayakan semua orang.",
    "tidak-menggunakan-helm": "Helm melindungi kepala dari cedera fatal. "
                              "Pakai helm SNI di setiap perjalanan, sependek apa pun.",
}
VIOLATION_CONF = float(os.getenv("VIOLATION_CONF", "0.65"))  # lebih ketat khusus kelas pelanggaran
MIN_HITS = int(os.getenv("MIN_HITS", "3"))  # minimal N hasil deteksi berturut-turut ...
MIN_SECONDS = float(os.getenv("MIN_SECONDS", "0.7"))  # ... DAN terlihat minimal sekian detik (tidak tergantung FPS)
HIT_GRACE_SECONDS = 0.5      # jeda tak terdeteksi yang masih ditoleransi sebelum hitungan diulang
TRACK_MAX_AGE_SECONDS = 0.8  # objek yang hilang sekian detik dianggap objek baru
# Batas confidence minimum tambahan per kelas (dipakai kalau lebih tinggi dari VIOLATION_CONF).
# Titik awal untuk menekan salah deteksi bonceng 3; sesuaikan setelah uji lapangan.
VIOLATION_CONF_MIN_PER_CLASS = {"berbonceng-3": 0.75}
BOX_MAX_AGE_SECONDS = float(os.getenv("BOX_MAX_AGE_SECONDS", "0.6"))  # kotak deteksi lebih tua dari ini tidak digambar
# Resolusi webcam laptop (0 = bawaan). Untuk HP, atur resolusi di aplikasinya (mis. IP Webcam).
CAPTURE_WIDTH = int(os.getenv("CAPTURE_WIDTH", "0"))
CAPTURE_HEIGHT = int(os.getenv("CAPTURE_HEIGHT", "0"))
COOLDOWN_SECONDS = int(os.getenv("COOLDOWN_SECONDS", "30"))  # jeda minimal antar notifikasi per jenis
MAX_NOTIF_PER_10MIN = int(os.getenv("MAX_NOTIF_PER_10MIN", "10"))

# ====== BLUR / PRIVASI ======
# Wajah: detektor wajah YuNet (diunduh otomatis sekali) + Haar sebagai cadangan.
FACE_MODEL_PATH = "models/face_detection_yunet.onnx"
FACE_SCORE = float(os.getenv("FACE_SCORE", "0.5"))  # turunkan (0.4) kalau ada wajah yang lolos
# "Wajah" yang lebih besar dari porsi ini terhadap lebar/tinggi frame dianggap salah deteksi (mis. lampu motor
# atau pantulan hujan di rekaman malam) dan diabaikan, supaya seluruh gambar tidak ikut ter-blur. 0 = nonaktif.
FACE_MAX_FRACTION = float(os.getenv("FACE_MAX_FRACTION", "0.6"))
# Cadangan kasar kepala, dipakai per kotak kalau wajah terdeteksi di dalam kotak itu kurang dari yang diharapkan:
EXPECTED_FACES = {"berbonceng-3": 3}  # kelas lain dianggap 1 wajah per kotak
BLUR_GROUP_FRACTION = 0.35   # tinggi area kepala untuk kotak kelompok (berbonceng-3)
BLUR_HEAD_FRACTION = 0.20    # tinggi area kepala dari atas kotak
BLUR_HEAD_WIDTH = 0.60       # lebar area kepala (porsi lebar kotak, di tengah)
BLUR_STRENGTH = 0.4          # kekuatan blur (0.3 sampai 0.7)
# Fallback jika model plat tidak tersedia: blur area bawah kotak pelanggar sebagai langkah privasi tambahan.
PLATE_FALLBACK_BOTTOM_FRACTION = 0.30
# Padding kotak plat terdeteksi agar tepi nomor tidak lolos blur.
PLATE_BLUR_PADDING = 0.15
# Dipakai hanya bila CROP_TO_VIOLATOR=true: potong sebagian bawah crop setelah blur.
CROP_BOTTOM_CUT = 0.0
# Kotak penanda pelanggar pada gambar bukti (digambar SETELAH blur, jadi wajah tetap tersamarkan).
DRAW_VIOLATION_BOXES = _bool("DRAW_VIOLATION_BOXES", "true")
VIOLATION_BOX_COLORS = {  # warna BGR per kelas
    "tidak-menggunakan-helm": (0, 0, 255),   # merah
    "berbonceng-3": (0, 140, 255),           # oranye
}
# Gambar bukti: bawaan = foto utuh, wajah dan plat nomor terdeteksi di-blur.
CROP_TO_VIOLATOR = _bool("CROP_TO_VIOLATOR", "false")  # true = crop ke area pelanggar + potong bagian bawah
MAX_IMAGE_WIDTH = int(os.getenv("MAX_IMAGE_WIDTH", "0"))  # 0 = ukuran asli; isi mis. 800 untuk memperkecil

# ====== TELEGRAM ======
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_OPERATOR_CHAT_ID = int(os.getenv("TELEGRAM_OPERATOR_CHAT_ID", "0") or 0)

# ====== CLOUDINARY + INSTAGRAM ======
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "")
IG_USER_ID = os.getenv("IG_USER_ID", "")
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
IG_API_VERSION = os.getenv("IG_API_VERSION", "v26.0")
IG_DRY_RUN = _bool("IG_DRY_RUN", "true")  # true = simulasi, tidak benar-benar posting
MAX_POSTS_PER_HOUR = int(os.getenv("MAX_POSTS_PER_HOUR", "5"))

# ====== BUKTI / PENYIMPANAN ======
EVIDENCE_DIR = "evidence"
DELETE_EVIDENCE = _bool("DELETE_EVIDENCE", "true")  # hapus file setelah ditolak/diposting
PENDING_TTL_HOURS = float(os.getenv("PENDING_TTL_HOURS", "6"))  # item pending lama dihapus otomatis
os.makedirs(EVIDENCE_DIR, exist_ok=True)
STATUS_FILE = os.path.join(EVIDENCE_DIR, "status.json")  # ditulis main.py, dibaca dashboard
STOP_FILE = os.path.join(EVIDENCE_DIR, "stop.flag")      # dibuat dashboard untuk menghentikan main.py
LOG_FILE = os.path.join(EVIDENCE_DIR, "main.log")        # keluaran main.py saat dijalankan dari dashboard

# ====== VIDEO LANGSUNG DI DASHBOARD (MJPEG) ======
LIVE_STREAM = _bool("LIVE_STREAM", "false")
LIVE_STREAM_HOST = os.getenv("LIVE_STREAM_HOST", "127.0.0.1")  # 0.0.0.0 = bisa dibuka dari HP (hati-hati: frame mentah)
LIVE_STREAM_PORT = int(os.getenv("LIVE_STREAM_PORT", "8765"))

CAPTION_TEMPLATE = (
    "⚠️ POTENSI PELANGGARAN TERDETEKSI\n\n"
    "Jenis: {violations}\n"
    "Waktu: {timestamp} WIB\n\n"
    "{education}\n\n"
    "ℹ️ Diposting otomatis oleh sistem AI (prototipe project UAS Machine Learning) "
    "setelah ditinjau operator. Hasil deteksi bisa keliru. "
    "Wajah disamarkan secara otomatis dan bisa tidak sempurna. Bukan tuduhan atau sanksi resmi.\n\n"
    "{hashtags}"
)
HASHTAGS = "#KeselamatanBerkendara #SafetyRiding #ComputerVision #ProjectUAS"
TIMEZONE = "Asia/Jakarta"

