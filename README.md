# Sistem Deteksi Pelanggaran Pengendara Motor

> Prototipe akademik untuk mendeteksi **pengendara tanpa helm** dan **motor yang membawa tiga orang**. Sistem membantu operator meninjau potensi pelanggaran; hasil model bukan bukti pasti, keputusan penindakan, atau pengganti pemeriksaan manusia.

Dashboard menggunakan Streamlit. Sumbernya dapat berupa webcam, stream kamera HP/RTSP, foto, atau video. Bukti yang memenuhi ambang deteksi dianonimkan, diberi kotak penanda, lalu dapat ditinjau melalui dashboard atau dikirim ke operator melalui Telegram. Jika operator menyetujui lewat Telegram, sistem dapat mengirim foto ke Instagram; mode simulasi aktif secara bawaan.

## Alur sistem

```mermaid
flowchart LR
  A[Webcam / stream HP / foto / video] --> B[RF-DETR lokal]
  B --> C{Potensi pelanggaran?}
  C -->|Video/live: confidence dan deteksi berulang| D[Blur wajah dan buat bukti berlabel]
  C -->|Foto: satu kali, confidence| D
  D --> E[Disimpan di evidence/]
  E --> F{Telegram diaktifkan?}
  F -->|Ya| G[Operator meninjau di Telegram]
  G -->|Tolak| H[Bukti lokal dihapus bila DELETE_EVIDENCE aktif]
  G -->|Setujui| I[Cloudinary lalu Instagram]
  F -->|Tidak| J[Ditinjau dari dashboard]
  K[Dashboard Streamlit] -. mulai / berhenti / status / analitik / tinjau .-> B
```

## Fitur

- Deteksi lokal dengan **RF-DETR Small** (`models/weights.pt`) dan tiga kelas model: `berbonceng-3`, `memakai-helm`, dan `tidak-menggunakan-helm`.
- Input webcam laptop, stream HP melalui IP Webcam/RTSP (dengan penyimpanan preset URL), foto (`jpg`, `jpeg`, `png`, `webp`), atau video (`mp4`, `avi`, `mov`, `mkv`).
- Video diproses per sampel frame; kamera live mengambil frame terbaru agar antrean stream tidak menumpuk.
- Foto dianalisis satu kali. Foto tidak dapat memenuhi syarat deteksi berulang yang dipakai untuk video/live, sehingga operator perlu memeriksa hasilnya dengan teliti.
- Bukti menutupi wajah yang terdeteksi (YuNet + cadangan Haar) dan, secara bawaan, menggambar kotak serta label kelas di sekitar objek yang terdeteksi.
- **Dashboard Streamlit** (`dashboard.py`) dengan sidebar ringkasan operasional dan 4 tab utama:
  - **Pemantauan**: KPI perangkat/FPS/total pelanggaran/tingkat persetujuan, live stream MJPEG, panel tinjauan cepat untuk bukti berstatus *Menunggu*, aktivitas terbaru, dan log sistem yang ter-refresh otomatis setiap 3 detik saat berjalan.
  - **Analitik**: filter rentang waktu & status, 3 ringkasan insight otomatis (pelanggaran paling sering, jam paling rawan WIB, akurasi tinjauan operator), grafik tren harian, proporsi jenis pelanggaran, distribusi jam rawan, ringkasan status, pratinjau tabel, serta ekspor laporan ke **CSV**.
  - **Riwayat bukti**: filter status (`Semua`, `Menunggu`, `Disetujui`, `Ditolak`, `Kedaluwarsa`, `Error`), filter jenis pelanggaran, pencarian teks, tombol **Setujui / Tolak** lokal (satuan maupun massal), dan modal **Detail** untuk melihat gambar ukuran penuh beserta caption.
  - **Pengaturan**: konfigurasi sumber video, preset kamera HP/RTSP (`evidence/camera_presets.json`), ambang deteksi & privasi yang tersimpan persisten (`evidence/dashboard_settings.json`), serta pembersihan folder `uploads/`.
- Telegram menyediakan tombol persetujuan dan penolakan. Hanya chat ID operator yang dikonfigurasi yang dapat memutuskan.
- Posting Instagram melalui Cloudinary dan Instagram Graph API, dengan batas posting per jam dan mode simulasi bawaan (`IG_DRY_RUN=true`).

## Mulai cepat di Windows

Gunakan Python 3.12. File `jalankan_dashboard.bat` menjalankan Streamlit dengan versi tersebut.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip uninstall -y opencv-python-headless opencv-python
py -3.12 -m pip install "opencv-python==4.12.0.88"
```

1. Pastikan `models/weights.pt` tersedia. Model deteksi wajah YuNet berada di `models/face_detection_yunet.onnx`; aplikasi mencoba mengunduhnya jika belum ada.
2. Salin `contoh.env` menjadi `.env` jika `.env` belum tersedia, lalu isi kredensial yang diperlukan. Jangan menimpa `.env` yang sudah berisi konfigurasi.
3. Jalankan `jalankan_dashboard.bat`, atau gunakan:
   ```powershell
   py -3.12 -m streamlit run dashboard.py
   ```
   (Atau `python -m streamlit run dashboard.py` jika Python 3.12 sudah menjadi `python` default).
4. Di tab **Pengaturan**, pilih sumber dan atur ambang. Tombol **Mulai** ada di bagian atas dashboard maupun di panel **Pemantauan**.

Untuk instalasi GPU NVIDIA, pasang PyTorch build CUDA yang sesuai melalui petunjuk resmi PyTorch. Paket `requirements.txt` memasang PyTorch CPU melalui dependensi RF-DETR secara bawaan.

## Menggunakan dashboard

### Webcam atau kamera HP

- Pilih **Webcam laptop**, atau pilih **HP (IP Webcam / RTSP)** lalu pilih preset tersimpan atau masukkan URL stream baru.
- Untuk IP Webcam, HP dan laptop harus bisa saling terhubung di jaringan yang sama. Atur kualitas/resolusi stream di aplikasi kamera HP.
- Live stream dashboard menampilkan frame asli dengan kotak deteksi, bukan frame yang sudah diburamkan. Secara bawaan server stream hanya dibuka di laptop (`127.0.0.1`). Opsi akses jaringan lokal tidak memiliki login; aktifkan hanya pada jaringan tepercaya.

### Upload foto atau video

- Pilih **Unggah file video atau foto**, lalu pilih file yang didukung.
- Foto diproses sebagai satu frame. Temuan yang melewati `VIOLATION_CONF` disimpan sebagai bukti.
- Video diproses bertahap sesuai `FILE_SAMPLE_EVERY`; setelah selesai, proses dapat tetap hidup untuk menunggu keputusan Telegram.
- File upload disimpan di `uploads/` menggunakan nama berbasis hash dan dapat dibersihkan melalui tombol **Bersihkan folder uploads** di tab **Pengaturan**.

### Meninjau bukti

- Jika Telegram aktif, operator menerima foto dan tombol **Setujui & Posting** atau **Tolak**.
- Operator juga dapat meninjau bukti berstatus **Menunggu** langsung di dashboard (melalui panel tinjauan cepat di tab **Pemantauan** atau di tab **Riwayat bukti**) untuk menandai status menjadi *Disetujui* atau *Ditolak* secara lokal.
- Saat proses sistem berjalan, item menunggu yang melewati `PENDING_TTL_HOURS` berubah menjadi kedaluwarsa. Jika `DELETE_EVIDENCE=true`, file bukti lokal dihapus setelah ditolak, berhasil diposting, atau kedaluwarsa; catatan laporan tetap berada di `evidence/items.json`.

## Menjalankan dari terminal

```powershell
py -3.12 main.py                         # webcam/VIDEO_SOURCE dari .env
py -3.12 main.py --image foto.jpg        # analisis satu foto
py -3.12 main.py --video klip.mp4        # analisis video
py -3.12 main.py --image foto.jpg --dry-run --no-window
py -3.12 main.py --video klip.mp4 --dry-run --no-window
py -3.12 tes_webcam.py                   # uji webcam sederhana
```

`--dry-run` mematikan pengiriman bukti ke Telegram dan menyimpan bukti secara lokal. Ini **berbeda** dari `IG_DRY_RUN`: variabel tersebut mengatur apakah persetujuan Telegram mensimulasikan atau benar-benar memublikasikan posting Instagram.

## Konfigurasi utama

Rahasia dan pengaturan yang sering berubah dibaca dari `.env`. Nilai bawaan terlihat di `config.py` dan `contoh.env`.

| Pengaturan | Bawaan | Kegunaan |
|---|---:|---|
| `VIDEO_SOURCE` | `0` | Webcam laptop (`0`) atau URL/path sumber video saat menjalankan `main.py` langsung. Dashboard mengatur sumbernya saat tombol Mulai ditekan. |
| `THRESHOLD` | `0.5` | Ambang prediksi model. |
| `VIOLATION_CONF` | `0.65` | Ambang confidence untuk melaporkan kelas pelanggaran. Juga dapat diatur melalui dashboard. |
| `MIN_HITS` | `3` | Jumlah deteksi berurutan sebelum laporan dibuat pada video/live. |
| `FILE_SAMPLE_EVERY` | `7` | Untuk video file, proses satu dari setiap N frame. |
| `COOLDOWN_SECONDS` | `30` | Jeda laporan per kelas; dapat diatur melalui dashboard. |
| `MAX_NOTIF_PER_10MIN` | `10` | Batas laporan selama 10 menit. |
| `FACE_SCORE` | `0.5` | Ambang detektor wajah. |
| `FACE_MAX_FRACTION` | `0.6` | Abaikan kotak wajah yang terlalu besar dan kemungkinan salah deteksi; `0` menonaktifkan batas ini. |
| `DRAW_VIOLATION_BOXES` | `true` | Gambar kotak dan label pada bukti. |
| `CROP_TO_VIOLATOR` | `false` | Jika `true`, crop bukti ke area deteksi dan potong bagian bawah. Ini bukan jaminan bahwa plat nomor tidak terlihat. |
| `MAX_IMAGE_WIDTH` | `0` | `0` mempertahankan lebar gambar; nilai positif mengecilkan gambar yang lebih lebar. |
| `IG_DRY_RUN` | `true` | `true` menyimulasikan posting Instagram; `false` mengaktifkan posting nyata setelah operator menyetujui. |
| `MAX_POSTS_PER_HOUR` | `5` | Batas posting Instagram per jam. |
| `DELETE_EVIDENCE` | `true` | Hapus file bukti lokal setelah item selesai diproses. |
| `PENDING_TTL_HOURS` | `6` | Lama item boleh menunggu sebelum kedaluwarsa. |
| `LIVE_STREAM` | `false` di `.env` | Stream MJPEG dashboard; dashboard menerapkan nilai toggle saat sistem dimulai. |
| `LIVE_STREAM_HOST` | `127.0.0.1` | Host stream. `0.0.0.0` membuka akses dari jaringan lokal tanpa login. |
| `LIVE_STREAM_PORT` | `8765` | Port server MJPEG. |
| `DASHBOARD_PASSWORD` | kosong | Password opsional untuk membuka dashboard. |

Integrasi menggunakan `TELEGRAM_BOT_TOKEN`, `TELEGRAM_OPERATOR_CHAT_ID`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`, `IG_USER_ID`, dan `IG_ACCESS_TOKEN`. Jangan menyalin nilai rahasia ke README, screenshot publik, atau chat.

## Batasan konfigurasi saat ini

Beberapa nilai yang ada di `config.py` belum disambungkan ke alur deteksi saat ini: `MIN_SECONDS`, `HIT_GRACE_SECONDS`, `TRACK_MAX_AGE_SECONDS`, `VIOLATION_CONF_MIN_PER_CLASS`, `CAPTURE_WIDTH`, dan `CAPTURE_HEIGHT`. Jangan mengandalkan nilai tersebut untuk mengubah perilaku sistem sebelum implementasinya disambungkan.

## Privasi dan batasan

- Model berjalan lokal. Bukti yang disimpan/dikirim dibuat dari frame yang dianonimkan dan dapat diberi kotak/label; blur wajah tidak selalu berhasil.
- Plat nomor **tidak dideteksi atau diburamkan**. Crop opsional hanya mengurangi area yang terlihat dan bukan jaminan privasi.
- Live MJPEG menampilkan frame kamera yang belum diburamkan. Hindari membuka stream ke jaringan yang tidak tepercaya.
- Kesalahan deteksi dapat terjadi karena resolusi, pencahayaan, sudut, jarak, occlusion, atau perbedaan data lapangan dengan data latih. Tinjau bukti secara manual sebelum tindakan atau publikasi.
- Foto bukti berisi orang lain di sekitar objek dapat ikut terekam. Gunakan bahan yang boleh diproses/dipublikasikan dan akun Instagram demo.
- Token Telegram, Cloudinary, dan Instagram ada di `.env`; jaga file itu dan jangan membagikannya.

## Struktur proyek

```text
UAS ML/
├── models/                  # weights.pt dan model wajah YuNet
├── evidence/                # bukti, items.json, status.json, log, stop.flag, preset & pengaturan dashboard
├── uploads/                 # foto/video yang diunggah lewat dashboard
├── dashboard.py             # dashboard Streamlit (pemantauan, analitik, riwayat, pengaturan)
├── main.py                  # proses deteksi dan alur bukti
├── config.py                # konfigurasi sistem
├── detector.py              # RF-DETR dan pemetaan kelas
├── sources.py               # webcam/stream dengan reconnect
├── violations.py            # tracking, ambang, cooldown, caption
├── anonymize.py             # blur, kotak bukti, crop dan rasio Instagram
├── control.py               # menjalankan/menghentikan proses utama
├── stream.py                # server video MJPEG lokal
├── telegram_service.py      # kirim bukti dan tangani keputusan operator
├── publisher.py             # Cloudinary dan Instagram Graph API
├── store.py                 # penyimpanan status bukti
├── net.py                   # HTTP dengan retry untuk gangguan sementara
├── tes_webcam.py            # skrip demo webcam terpisah
├── jalankan_dashboard.bat   # shortcut menjalankan dashboard di Windows
├── requirements.txt
├── contoh.env
└── .env                     # rahasia lokal; jangan dibagikan
```

## Evaluasi model

Bobot model tersedia di `models/weights.pt`, tetapi dataset dan laporan metrik evaluasi tidak ada di folder proyek ini. Tambahkan mAP, precision, recall, F1, perangkat, serta prosedur pengujian dari hasil evaluasi yang benar-benar dilakukan sebelum memakai angka performa dalam laporan.
