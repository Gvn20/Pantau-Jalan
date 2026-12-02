"""Dashboard web untuk menjalankan, memantau, dan menganalisis sistem deteksi pelanggaran."""
import hashlib
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

os.chdir(os.path.dirname(os.path.abspath(__file__)))

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import config
import control
import store

st.set_page_config(page_title="Sistem Deteksi Pelanggaran", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
  /* Hallmark · v2.0.0 · redesign: full · scope: app · theme: utilitarian-control */
  /* critique: cohesive stone-paper palette, sidebar operational snapshot, quick-review queue in live view, zero emoji icons, tabular figures */
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

  :root {
    --bg: #f5f5f2;
    --surface: #ffffff;
    --surface-alt: #eceee9;
    --ink: #16181d;
    --muted: #5a606e;
    --rule: #dfe1e6;
    --accent: #1e40af;
    --accent-hover: #1e3a8a;
    --accent-ink: #ffffff;
    --accent-soft: #eff4ff;
    --ok-bg: #ecfdf3;
    --ok-ink: #166534;
    --warn-bg: #fffbeb;
    --warn-ink: #92400e;
    --bad-bg: #fef2f2;
    --bad-ink: #991b1b;
    --neutral-bg: #eceef2;
    --neutral-ink: #475569;
    --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace;
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-pill: 999px;
  }

  html, body {
    overflow-x: clip;
    font-family: var(--font-sans);
    color: var(--ink);
  }

  .stApp {
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
  }

  [data-testid="stHeader"] {
    background: var(--bg);
    border-bottom: 1px solid var(--rule);
  }

  [data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--rule);
  }

  .main .block-container {
    max-width: 1440px;
    padding: 1.4rem 2rem 3rem;
  }

  h1, h2, h3, h4 {
    font-family: var(--font-sans);
    color: var(--ink);
    letter-spacing: -0.02em;
    font-weight: 700;
    overflow-wrap: break-word;
    min-width: 0;
  }

  [data-testid="stMetric"],
  [data-testid="stVerticalBlockBorderWrapper"] > div {
    background: var(--surface);
    border: 1px solid var(--rule);
    border-radius: var(--radius-md);
    box-shadow: none;
    padding: 16px 18px;
  }

  [data-testid="stMetricLabel"] {
    color: var(--muted);
    font-size: 0.875rem;
    font-weight: 500;
  }

  [data-testid="stMetricValue"] {
    color: var(--ink);
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }

  .stButton > button,
  .stDownloadButton > button {
    font-family: var(--font-sans);
    border-radius: var(--radius-sm);
    font-weight: 600;
    min-height: 2.45rem;
    border: 1px solid var(--rule);
    transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
  }

  .stButton > button[kind="primary"] {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--accent-ink);
  }

  .stButton > button[kind="primary"]:hover {
    background: var(--accent-hover);
    border-color: var(--accent-hover);
  }

  .stButton > button:focus-visible,
  .stDownloadButton > button:focus-visible,
  input:focus-visible,
  select:focus-visible,
  textarea:focus-visible,
  [tabindex]:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
    transition: none;
  }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
      transition: none !important;
      animation: none !important;
    }
  }

  [data-testid="stFileUploader"] section {
    border-radius: var(--radius-md);
    background: var(--surface);
    border: 1px dashed var(--rule);
  }

  [data-testid="stDataFrame"] {
    border-radius: var(--radius-md);
    border: 1px solid var(--rule);
    font-variant-numeric: tabular-nums;
    overflow: hidden;
  }

  [data-baseweb="tab-list"] {
    gap: 24px;
    border-bottom: 1px solid var(--rule);
    margin-bottom: 0.5rem;
  }

  [data-baseweb="tab"] {
    font-family: var(--font-sans);
    font-size: 0.95rem;
    font-weight: 600;
    padding: 10px 4px;
    color: var(--muted);
  }

  [aria-selected="true"] {
    color: var(--accent) !important;
  }

  .brand-row {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .brand-mark {
    width: 36px;
    height: 36px;
    border-radius: var(--radius-sm);
    background: var(--accent-soft);
    border: 1px solid var(--rule);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: var(--accent);
    flex-shrink: 0;
  }
  .app-title {
    margin: 0;
    font-size: 1.55rem;
    font-weight: 700;
    line-height: 1.15;
    color: var(--ink);
  }
  .app-subtitle {
    margin: 2px 0 0;
    font-size: 0.875rem;
    color: var(--muted);
  }

  .pill {
    display: inline-flex;
    align-items: center;
    border-radius: var(--radius-pill);
    padding: 4px 11px;
    font-size: 0.8125rem;
    font-weight: 600;
    margin-right: 6px;
  }
  .pill-run { background: var(--ok-bg); color: var(--ok-ink); }
  .pill-stop { background: var(--neutral-bg); color: var(--neutral-ink); }
  .pill-dry { background: var(--warn-bg); color: var(--warn-ink); }
  .pill-live { background: var(--accent-soft); color: var(--accent); }

  .badge {
    display: inline-block;
    border-radius: var(--radius-sm);
    padding: 2px 8px;
    font-size: 0.78rem;
    font-weight: 600;
  }
  .badge-posted { background: var(--ok-bg); color: var(--ok-ink); }
  .badge-pending { background: var(--warn-bg); color: var(--warn-ink); }
  .badge-rejected { background: var(--bad-bg); color: var(--bad-ink); }
  .badge-expired { background: var(--neutral-bg); color: var(--neutral-ink); }
  .badge-error { background: var(--bad-bg); color: var(--bad-ink); }

  .meta-line {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-top: 6px;
    margin-bottom: 10px;
    font-size: 0.8125rem;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }
  .meta-id {
    font-family: var(--font-mono);
    font-size: 0.78rem;
    color: var(--ink);
    background: var(--surface-alt);
    padding: 1px 6px;
    border-radius: var(--radius-sm);
  }

  .insight-strip {
    background: var(--surface);
    border: 1px solid var(--rule);
    border-left: 3px solid var(--accent);
    border-radius: var(--radius-md);
    padding: 12px 16px;
    margin-bottom: 14px;
  }
  .insight-label {
    font-size: 0.8125rem;
    color: var(--muted);
    margin-bottom: 2px;
  }
  .insight-val {
    font-size: 1rem;
    font-weight: 700;
    color: var(--ink);
    font-variant-numeric: tabular-nums;
  }

  .kv-list {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 8px 12px;
    font-size: 0.875rem;
    margin-top: 8px;
    margin-bottom: 10px;
    font-variant-numeric: tabular-nums;
  }
  .kv-key { color: var(--muted); }
  .kv-val {
    font-family: var(--font-mono);
    font-size: 0.82rem;
    color: var(--ink);
    text-align: right;
  }

  .guide-step {
    font-size: 0.85rem;
    color: var(--muted);
    line-height: 1.5;
    padding: 6px 0;
    border-bottom: 1px solid var(--rule);
  }
  .guide-step:last-child { border-bottom: none; }
  .guide-num {
    font-family: var(--font-mono);
    font-weight: 600;
    color: var(--accent);
    margin-right: 6px;
  }

  hr { border-color: var(--rule); }
</style>
""", unsafe_allow_html=True)

PASSWORD = os.getenv("DASHBOARD_PASSWORD", "")
if PASSWORD and not st.session_state.get("ok"):
    st.markdown("### Akses Dashboard")
    pw = st.text_input("Password dashboard", type="password")
    if pw == PASSWORD:
        st.session_state["ok"] = True
        st.rerun()
    elif pw:
        st.error("Password salah.")
    st.stop()

STATUS_LABEL = {
    "pending": "Menunggu",
    "posted": "Disetujui",
    "rejected": "Ditolak",
    "error": "Error",
    "expired": "Kedaluwarsa",
}
STATUS_COLORS = {
    "Disetujui": "#166534",
    "Menunggu": "#d97706",
    "Ditolak": "#b91c1c",
    "Kedaluwarsa": "#64748b",
    "Error": "#7f1d1d",
}
PRESETS_FILE = os.path.join(config.EVIDENCE_DIR, "camera_presets.json")
SETTINGS_FILE = os.path.join(config.EVIDENCE_DIR, "dashboard_settings.json")
UPLOADS_DIR = "uploads"
TZ = ZoneInfo(config.TIMEZONE)


def _default_settings() -> dict:
    return {
        "conf": float(config.VIOLATION_CONF),
        "hits": int(config.MIN_HITS),
        "cooldown": int(config.COOLDOWN_SECONDS),
        "stream_on": True,
        "buka_jaringan": False,
        "kirim_tg": bool(config.TELEGRAM_BOT_TOKEN),
        "jendela": False,
    }


def _load_settings() -> dict:
    defaults = _default_settings()
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                saved = json.load(f)
                if isinstance(saved, dict):
                    defaults.update(saved)
        except (OSError, ValueError):
            pass
    return defaults


def _save_settings(data: dict) -> None:
    os.makedirs(config.EVIDENCE_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _load_presets() -> list[dict]:
    if os.path.exists(PRESETS_FILE):
        try:
            with open(PRESETS_FILE, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return data
        except (OSError, ValueError):
            pass
    default_url = (
        config.VIDEO_SOURCE
        if isinstance(config.VIDEO_SOURCE, str) and "://" in config.VIDEO_SOURCE
        else "http://192.168.1.10:8080/video"
    )
    return [{"name": "Kamera HP Default", "url": default_url}]


def _save_presets(presets: list[dict]) -> None:
    os.makedirs(config.EVIDENCE_DIR, exist_ok=True)
    with open(PRESETS_FILE, "w", encoding="utf-8") as f:
        json.dump(presets, f, indent=2, ensure_ascii=False)


def _uploads_stats() -> tuple[int, float]:
    if not os.path.exists(UPLOADS_DIR):
        return 0, 0.0
    files = [os.path.join(UPLOADS_DIR, name) for name in os.listdir(UPLOADS_DIR)]
    files = [p for p in files if os.path.isfile(p)]
    total_mb = sum(os.path.getsize(p) for p in files) / (1024 * 1024)
    return len(files), total_mb


def _clear_uploads() -> int:
    if not os.path.exists(UPLOADS_DIR):
        return 0
    removed = 0
    for name in os.listdir(UPLOADS_DIR):
        path = os.path.join(UPLOADS_DIR, name)
        if os.path.isfile(path):
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
    return removed


def _decide_local(item_id: str, approve: bool) -> None:
    item = store.get(item_id)
    if not item:
        return
    new_status = "posted" if approve else "rejected"
    store.update(item_id, status=new_status)
    if not approve and config.DELETE_EVIDENCE:
        img_path = item.get("image_path")
        if isinstance(img_path, str) and os.path.exists(img_path):
            try:
                os.remove(img_path)
            except OSError:
                pass


def _load_evidence_df() -> pd.DataFrame:
    items = store.all_items()
    rows = []
    for iid, it in items.items():
        created_at = float(it.get("created_at", 0) or 0)
        dt = datetime.fromtimestamp(created_at, TZ)
        v_list = it.get("violations", []) or []
        v_unique = sorted(set(v_list))
        jenis = ", ".join(config.VIOLATION_CLASSES.get(v, v) for v in v_unique) or "Pelanggaran"
        status_key = it.get("status", "pending")
        rows.append({
            "id": iid,
            "waktu": dt,
            "tanggal": dt.date(),
            "jam": dt.hour,
            "violations_raw": v_list,
            "jenis": jenis,
            "status_key": status_key,
            "status": STATUS_LABEL.get(status_key, status_key),
            "image": it.get("image_path"),
            "caption": it.get("caption", ""),
        })
    if not rows:
        return pd.DataFrame(
            columns=["id", "waktu", "tanggal", "jam", "violations_raw", "jenis", "status_key", "status", "image", "caption"]
        )
    return pd.DataFrame(rows).sort_values("waktu", ascending=False).reset_index(drop=True)


def _style_chart(chart: alt.Chart) -> alt.Chart:
    """Terapkan tata gaya chart Hallmark: grid tipis solid, tanpa bingkai ganda, teks netral."""
    return (
        chart.configure_view(strokeWidth=0)
        .configure_axis(
            gridColor="#dfe1e6",
            gridDash=[],
            domainColor="#dfe1e6",
            tickColor="#dfe1e6",
            labelColor="#5a606e",
            titleColor="#16181d",
            labelFont="Plus Jakarta Sans",
            titleFont="Plus Jakarta Sans",
            labelFontSize=12,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#16181d",
            titleColor="#5a606e",
            labelFont="Plus Jakarta Sans",
            titleFont="Plus Jakarta Sans",
        )
    )


@st.dialog("Detail bukti pelanggaran", width="large")
def _show_detail_dialog(row_dict: dict) -> None:
    img_path = row_dict.get("image")
    if isinstance(img_path, str) and os.path.exists(img_path):
        st.image(img_path, use_container_width=True)
    else:
        st.info("File gambar tidak tersedia atau sudah dibersihkan.")

    st.markdown(f"### {row_dict['jenis']}")
    badge_cls = f"badge-{row_dict['status_key']}" if row_dict["status_key"] in STATUS_LABEL else "badge-expired"
    st.markdown(
        f"<div class='meta-line'>"
        f"<span class='badge {badge_cls}'>{row_dict['status']}</span>"
        f"<span>{row_dict['waktu'].strftime('%d %b %Y, %H:%M:%S WIB')}</span>"
        f"<code class='meta-id'>{row_dict['id']}</code>"
        f"</div>",
        unsafe_allow_html=True,
    )
    if row_dict.get("caption"):
        st.markdown("**Caption laporan**")
        st.code(row_dict["caption"], language="text")

    if row_dict["status_key"] == "pending":
        d1, d2 = st.columns(2)
        if d1.button("Setujui bukti", key=f"dlg_app_{row_dict['id']}", type="primary", use_container_width=True):
            _decide_local(row_dict["id"], True)
            st.toast(f"Bukti {row_dict['id']} disetujui.")
            st.rerun()
        if d2.button("Tolak bukti", key=f"dlg_rej_{row_dict['id']}", use_container_width=True):
            _decide_local(row_dict["id"], False)
            st.toast(f"Bukti {row_dict['id']} ditolak.")
            st.rerun()


# ====== STATE AWAL ======
running = control.is_running()
status_info = control.read_status() or {}
saved_cfg = _load_settings()
df_all = _load_evidence_df()

# ====== SIDEBAR OPERASIONAL ======
with st.sidebar:
    st.markdown("### Ringkasan sistem")
    pending_total = int((df_all["status_key"] == "pending").sum()) if not df_all.empty else 0
    approved_total = int((df_all["status_key"] == "posted").sum()) if not df_all.empty else 0
    st.markdown(
        f"<div class='kv-list'>"
        f"<span class='kv-key'>Status proses</span><span class='kv-val'>{status_info.get('state', 'berhenti') if running else 'berhenti'}</span>"
        f"<span class='kv-key'>Mode sumber</span><span class='kv-val'>{status_info.get('mode', '-') if running else '-'}</span>"
        f"<span class='kv-key'>Total bukti</span><span class='kv-val'>{len(df_all)}</span>"
        f"<span class='kv-key'>Menunggu tinjauan</span><span class='kv-val'>{pending_total}</span>"
        f"<span class='kv-key'>Disetujui</span><span class='kv-val'>{approved_total}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )
    if st.button("Segarkan data", use_container_width=True):
        st.rerun()

    st.divider()
    st.markdown("### Konfigurasi aktif")
    st.markdown(
        f"<div class='kv-list'>"
        f"<span class='kv-key'>Confidence min</span><span class='kv-val'>{saved_cfg['conf']:.2f}</span>"
        f"<span class='kv-key'>Min hits</span><span class='kv-val'>{saved_cfg['hits']}</span>"
        f"<span class='kv-key'>Cooldown</span><span class='kv-val'>{saved_cfg['cooldown']} dtk</span>"
        f"<span class='kv-key'>Telegram</span><span class='kv-val'>{'aktif' if saved_cfg['kirim_tg'] else 'dry-run'}</span>"
        f"<span class='kv-key'>Instagram</span><span class='kv-val'>{'simulasi' if config.IG_DRY_RUN else 'live'}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("### Alur kerja operator")
    st.markdown(
        "<div class='guide-step'><span class='guide-num'>01</span>Pilih kamera atau unggah media di tab Pengaturan.</div>"
        "<div class='guide-step'><span class='guide-num'>02</span>Tekan Mulai untuk menjalankan deteksi RF-DETR.</div>"
        "<div class='guide-step'><span class='guide-num'>03</span>Tinjau bukti yang masuk di Pemantauan, Riwayat, atau Telegram.</div>",
        unsafe_allow_html=True,
    )

# ====== HEADER & KENDALI UTAMA ======
head_col, badge_col, start_col, stop_col = st.columns([5.2, 2.6, 1.05, 1.15], vertical_alignment="center")
with head_col:
    st.markdown(
        "<div class='brand-row'>"
        "<div class='brand-mark'>"
        "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z'/>"
        "<path d='m9 12 2 2 4-4'/>"
        "</svg>"
        "</div>"
        "<div>"
        "<h2 class='app-title'>Sistem Deteksi Pelanggaran</h2>"
        "<p class='app-subtitle'>Pemantauan pengendara tanpa helm dan berboncengan tiga</p>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )
with badge_col:
    state_pill = (
        f"<span class='pill pill-run'>{status_info.get('state', 'berjalan').capitalize()}</span>"
        if running
        else "<span class='pill pill-stop'>Berhenti</span>"
    )
    ig_mode = status_info.get("ig_dry_run", config.IG_DRY_RUN)
    ig_pill = (
        "<span class='pill pill-dry'>IG Simulasi</span>"
        if ig_mode
        else "<span class='pill pill-live'>IG Aktif</span>"
    )
    st.markdown(f"{state_pill}{ig_pill}", unsafe_allow_html=True)
with start_col:
    if st.button("Mulai", type="primary", disabled=running, use_container_width=True):
        st.session_state["start_requested"] = True
with stop_col:
    if st.button("Berhenti", disabled=not running, use_container_width=True):
        with st.spinner("Menghentikan sistem..."):
            control.stop()
        st.rerun()

live_tab, analytics_tab, history_tab, settings_tab = st.tabs([
    "Pemantauan",
    "Analitik",
    "Riwayat bukti",
    "Pengaturan",
])

# ====== TAB PENGATURAN ======
with settings_tab:
    left, right = st.columns([1, 1], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Sumber video")
            sumber = st.radio(
                "Pilih sumber video",
                ["Webcam laptop", "HP (IP Webcam / RTSP)", "Unggah file video atau foto"],
                disabled=running,
            )
            url, upload_path, upload_kind = "", "", ""
            if sumber.startswith("HP"):
                presets = _load_presets()
                preset_names = [f"{p['name']} ({p['url']})" for p in presets] + ["Masukkan URL baru"]
                chosen = st.selectbox("Preset kamera HP / RTSP", preset_names, disabled=running)
                if chosen == "Masukkan URL baru":
                    url = st.text_input("Alamat stream HP / RTSP", value="http://192.168.1.10:8080/video", disabled=running)
                    p_col1, p_col2 = st.columns([2, 1], vertical_alignment="bottom")
                    new_name = p_col1.text_input("Nama preset (opsional)", placeholder="Mis. Kamera Gerbang", disabled=running)
                    if p_col2.button("Simpan preset", disabled=running or not url.strip(), use_container_width=True):
                        label = new_name.strip() or f"Kamera {len(presets) + 1}"
                        presets.append({"name": label, "url": url.strip()})
                        _save_presets(presets)
                        st.toast(f"Preset '{label}' disimpan.")
                        st.rerun()
                else:
                    idx = preset_names.index(chosen)
                    url = st.text_input("Alamat stream HP / RTSP", value=presets[idx]["url"], disabled=running)
                    if len(presets) > 1 and st.button("Hapus preset terpilih", disabled=running):
                        removed_name = presets.pop(idx)["name"]
                        _save_presets(presets)
                        st.toast(f"Preset '{removed_name}' dihapus.")
                        st.rerun()
            elif sumber == "Unggah file video atau foto":
                up = st.file_uploader(
                    "Pilih file video atau foto",
                    type=["jpg", "jpeg", "png", "webp", "mp4", "avi", "mov", "mkv"],
                    disabled=running,
                    key="media_upload",
                )
                if up:
                    ext = os.path.splitext(up.name)[1].lower()
                    upload_kind = "image" if ext in {".jpg", ".jpeg", ".png", ".webp"} else "video"
                    digest = hashlib.sha256(up.getvalue()).hexdigest()[:16]
                    os.makedirs(UPLOADS_DIR, exist_ok=True)
                    upload_path = os.path.join(UPLOADS_DIR, f"{digest}{ext}")
                    with open(upload_path, "wb") as f:
                        f.write(up.getbuffer())
                    if upload_kind == "image":
                        st.image(up, caption="Foto akan dianalisis satu kali.", use_container_width=True)
                    else:
                        st.video(up)

            stream_on = st.toggle("Live stream dashboard (MJPEG)", value=bool(saved_cfg["stream_on"]), disabled=running)
            buka_jaringan = st.toggle(
                "Izinkan akses stream dari jaringan lokal",
                value=bool(saved_cfg["buka_jaringan"]),
                disabled=running or not stream_on,
                help="Stream video mentah tanpa login. Aktifkan hanya pada jaringan tepercaya.",
            )

        with st.container(border=True):
            st.subheader("Penyimpanan sementara")
            up_count, up_mb = _uploads_stats()
            st.caption(f"Folder uploads berisi {up_count} file ({up_mb:.2f} MB).")
            if st.button("Bersihkan folder uploads", disabled=running or up_count == 0):
                removed = _clear_uploads()
                st.toast(f"{removed} file upload berhasil dihapus.")
                st.rerun()

    with right:
        with st.container(border=True):
            st.subheader("Ambang deteksi dan pelanggaran")
            conf = st.slider("Confidence minimum pelanggaran", 0.50, 0.95, float(saved_cfg["conf"]), 0.05, disabled=running)
            hits = st.slider("Deteksi berturut-turut sebelum dilaporkan", 1, 8, int(saved_cfg["hits"]), disabled=running)
            cooldown = st.slider("Cooldown notifikasi (detik)", 5, 180, int(saved_cfg["cooldown"]), 5, disabled=running)
        with st.container(border=True):
            st.subheader("Privasi dan integrasi")
            kirim_tg = st.toggle("Kirim bukti ke Telegram untuk persetujuan", value=bool(saved_cfg["kirim_tg"]), disabled=running)
            jendela = st.toggle("Tampilkan jendela OpenCV di laptop", value=bool(saved_cfg["jendela"]), disabled=running)
            st.caption("Bukti wajah dianonimkan sebelum disimpan. Persetujuan Instagram tetap dikendalikan operator melalui Telegram.")

    s_btn1, s_btn2, _ = st.columns([1.2, 1.2, 3])
    if s_btn1.button("Simpan pengaturan", type="primary", disabled=running, use_container_width=True):
        _save_settings({
            "conf": conf,
            "hits": hits,
            "cooldown": cooldown,
            "stream_on": stream_on,
            "buka_jaringan": buka_jaringan,
            "kirim_tg": kirim_tg,
            "jendela": jendela,
        })
        st.toast("Pengaturan disimpan dan akan dipakai saat sistem dimulai.")
    if s_btn2.button("Reset bawaan", disabled=running, use_container_width=True):
        _save_settings(_default_settings())
        st.toast("Pengaturan dikembalikan ke nilai bawaan.")
        st.rerun()

    if st.session_state.pop("start_requested", False):
        _save_settings({
            "conf": conf,
            "hits": hits,
            "cooldown": cooldown,
            "stream_on": stream_on,
            "buka_jaringan": buka_jaringan,
            "kirim_tg": kirim_tg,
            "jendela": jendela,
        })
        env = {
            "VIOLATION_CONF": conf,
            "MIN_HITS": hits,
            "COOLDOWN_SECONDS": cooldown,
            "SHOW_WINDOW": str(jendela).lower(),
            "LIVE_STREAM": str(stream_on).lower(),
            "LIVE_STREAM_HOST": "0.0.0.0" if buka_jaringan else "127.0.0.1",
        }
        args = []
        if sumber == "Webcam laptop":
            env["VIDEO_SOURCE"] = "0"
        elif sumber.startswith("HP"):
            env["VIDEO_SOURCE"] = url
        elif upload_path and upload_kind == "image":
            args += ["--image", upload_path]
        elif upload_path and upload_kind == "video":
            args += ["--video", upload_path]
        else:
            st.error("Pilih foto atau video terlebih dahulu di tab Pengaturan.")
            st.stop()
        if not kirim_tg:
            args.append("--dry-run")
        if not jendela:
            args.append("--no-window")
        control.start(args, env)
        st.rerun()

# ====== TAB PEMANTAUAN LANGSUNG ======
with live_tab:
    def _render_live_panels() -> None:
        cur_running = control.is_running()
        cur_status = control.read_status() or {}
        cur_df = _load_evidence_df()

        dev_label = cur_status.get("device", "-")
        dev_name = cur_status.get("device_name", "")
        device_text = f"{dev_label.upper()}" if dev_label and dev_label != "-" else "—"
        if cur_running and dev_name:
            device_text = f"{dev_label.upper()} ({dev_name[:18]})"

        total_items = len(cur_df)
        pending_df = cur_df[cur_df["status_key"] == "pending"] if not cur_df.empty else cur_df
        pending_count = len(pending_df)
        approved_count = int((cur_df["status_key"] == "posted").sum()) if not cur_df.empty else 0
        rejected_count = int((cur_df["status_key"] == "rejected").sum()) if not cur_df.empty else 0
        reviewed_total = approved_count + rejected_count
        approval_rate = f"{(approved_count / reviewed_total * 100):.0f}%" if reviewed_total > 0 else "—"

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Perangkat inferensi", device_text)
        m2.metric(
            "Kecepatan deteksi",
            f"{cur_status.get('detect_fps', 0)} FPS" if cur_running else "—",
            delta=f"Mode {cur_status.get('mode', '-')}" if cur_running else None,
        )
        m3.metric(
            "Total pelanggaran",
            total_items,
            delta=f"{pending_count} menunggu tinjauan" if pending_count else "Semua tertinjau",
            delta_color="off",
        )
        m4.metric(
            "Tingkat persetujuan",
            approval_rate,
            delta=f"{approved_count} disetujui, {rejected_count} ditolak" if reviewed_total else "Belum ada tinjauan",
            delta_color="off",
        )

        left, right = st.columns([1.2, 1], gap="large")
        with left.container(border=True):
            st.subheader("Kamera langsung")
            if cur_running and cur_status.get("live_stream") and cur_status.get("state") in ("berjalan", "memproses video"):
                port = cur_status.get("stream_port", config.LIVE_STREAM_PORT)
                conn_text = "Terhubung" if cur_status.get("connected") else "Menghubungkan ulang"
                st.caption(f"Status stream: {conn_text} (port {port})")
                components.html(
                    f"""<style>html,body{{margin:0;padding:0}}img{{width:100%;height:auto;max-height:560px;object-fit:contain;background:#111;border-radius:8px}}</style>
                    <img id="v"><script>let h='localhost';try{{h=window.parent.location.hostname||h}}catch(e){{}}
                    document.getElementById('v').src='http://'+h+':{port}/stream';</script>""",
                    height=580,
                )
            else:
                st.info("Sistem dalam keadaan berhenti. Atur sumber video di tab Pengaturan atau langsung mulai menggunakan sumber aktif.")
                st.markdown(
                    f"<div class='kv-list'>"
                    f"<span class='kv-key'>Sumber dipilih</span><span class='kv-val'>{sumber}</span>"
                    f"<span class='kv-key'>Confidence minimum</span><span class='kv-val'>{conf:.2f}</span>"
                    f"<span class='kv-key'>Deteksi berurutan</span><span class='kv-val'>{hits} frame</span>"
                    f"<span class='kv-key'>Pengiriman Telegram</span><span class='kv-val'>{'Aktif' if kirim_tg else 'Dry-Run'}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                if st.button("Mulai deteksi sekarang", type="primary", key="quick_start_live"):
                    st.session_state["start_requested"] = True
                    st.rerun()

        with right.container(border=True):
            if pending_count > 0:
                st.subheader(f"Perlu ditinjau ({pending_count})")
                newest = pending_df.iloc[0]
                if isinstance(newest["image"], str) and os.path.exists(newest["image"]):
                    st.image(newest["image"], use_container_width=True)
                st.markdown(f"**{newest['jenis']}**")
                st.markdown(
                    f"<div class='meta-line'>"
                    f"<span class='badge badge-pending'>Menunggu</span>"
                    f"<span>{newest['waktu'].strftime('%d %b %Y %H:%M')}</span>"
                    f"<code class='meta-id'>{newest['id']}</code>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                qa1, qa2, qa3 = st.columns(3)
                if qa1.button("Setujui", key=f"live_app_{newest['id']}", type="primary", use_container_width=True):
                    _decide_local(newest["id"], True)
                    st.toast(f"Bukti {newest['id']} disetujui.")
                    st.rerun()
                if qa2.button("Tolak", key=f"live_rej_{newest['id']}", use_container_width=True):
                    _decide_local(newest["id"], False)
                    st.toast(f"Bukti {newest['id']} ditolak.")
                    st.rerun()
                if qa3.button("Detail", key=f"live_det_{newest['id']}", use_container_width=True):
                    _show_detail_dialog(newest.to_dict())
                st.divider()

            r_head, r_btn = st.columns([3, 1], vertical_alignment="center")
            r_head.subheader("Aktivitas terbaru")
            if r_btn.button("Muat ulang", key="refresh_live", use_container_width=True):
                st.rerun()
            if not cur_df.empty:
                recent = cur_df.head(6).copy()
                recent_view = pd.DataFrame({
                    "Waktu": recent["waktu"].dt.strftime("%d/%m %H:%M"),
                    "Jenis pelanggaran": recent["jenis"],
                    "Status": recent["status"],
                })
                st.dataframe(recent_view, use_container_width=True, hide_index=True)
            else:
                st.caption("Belum ada bukti yang masuk.")

        with st.container(border=True):
            log_head, log_lines_col = st.columns([4, 1], vertical_alignment="center")
            log_head.subheader("Log sistem")
            log_lines = log_lines_col.selectbox("Jumlah baris", [10, 25, 50], label_visibility="collapsed", key="log_lines_sel")
            st.code(control.tail_log(log_lines) or "Menunggu log sistem...", language="text")

    if running:
        @st.fragment(run_every=3)
        def _live_fragment():
            _render_live_panels()
        _live_fragment()
    else:
        _render_live_panels()

# ====== TAB ANALITIK & LAPORAN ======
with analytics_tab:
    if df_all.empty:
        st.info("Belum ada data pelanggaran untuk dianalisis. Jalankan deteksi terlebih dahulu.")
    else:
        f_col1, f_col2, f_col3 = st.columns([2, 2, 1.4], vertical_alignment="bottom")
        range_opt = f_col1.selectbox(
            "Rentang waktu",
            ["Semua waktu", "24 jam terakhir", "7 hari terakhir", "30 hari terakhir"],
        )
        status_opts = sorted(df_all["status"].unique().tolist())
        selected_statuses = f_col2.multiselect("Filter status", status_opts, default=status_opts)

        now_tz = datetime.now(TZ)
        df_filtered = df_all.copy()
        if range_opt == "24 jam terakhir":
            df_filtered = df_filtered[df_filtered["waktu"] >= now_tz - timedelta(hours=24)]
        elif range_opt == "7 hari terakhir":
            df_filtered = df_filtered[df_filtered["waktu"] >= now_tz - timedelta(days=7)]
        elif range_opt == "30 hari terakhir":
            df_filtered = df_filtered[df_filtered["waktu"] >= now_tz - timedelta(days=30)]
        if selected_statuses:
            df_filtered = df_filtered[df_filtered["status"].isin(selected_statuses)]

        export_df = pd.DataFrame({
            "id": df_filtered["id"],
            "waktu_wib": df_filtered["waktu"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "jenis_pelanggaran": df_filtered["jenis"],
            "status": df_filtered["status"],
            "image_path": df_filtered["image"].fillna(""),
            "caption": df_filtered["caption"].str.replace("\n", " ", regex=False),
        })
        f_col3.download_button(
            "Unduh CSV",
            data=export_df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"laporan_pelanggaran_{now_tz.strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

        if df_filtered.empty:
            st.warning("Tidak ada data yang cocok dengan filter analitik.")
        else:
            exploded = []
            for vlist in df_filtered["violations_raw"]:
                for v in set(vlist):
                    exploded.append(config.VIOLATION_CLASSES.get(v, v))
            if exploded:
                v_series = pd.Series(exploded).value_counts()
                top_violation = f"{v_series.index[0]} ({v_series.iloc[0]} dari {len(exploded)}, {v_series.iloc[0] / len(exploded) * 100:.0f}%)"
            else:
                top_violation = "—"

            peak_hour = int(df_filtered["jam"].value_counts().index[0])
            peak_count = int(df_filtered["jam"].value_counts().iloc[0])

            app_f = int((df_filtered["status_key"] == "posted").sum())
            rej_f = int((df_filtered["status_key"] == "rejected").sum())
            rev_f = app_f + rej_f
            valid_ratio = f"{(app_f / rev_f * 100):.0f}% valid ({app_f} disetujui, {rej_f} ditolak)" if rev_f > 0 else "Belum ada tinjauan operator"

            in1, in2, in3 = st.columns(3)
            in1.markdown(
                f"<div class='insight-strip'><div class='insight-label'>Pelanggaran paling sering</div>"
                f"<div class='insight-val'>{top_violation}</div></div>",
                unsafe_allow_html=True,
            )
            in2.markdown(
                f"<div class='insight-strip'><div class='insight-label'>Jam paling rawan</div>"
                f"<div class='insight-val'>{peak_hour:02d}:00 - {peak_hour:02d}:59 WIB ({peak_count} insiden)</div></div>",
                unsafe_allow_html=True,
            )
            in3.markdown(
                f"<div class='insight-strip'><div class='insight-label'>Akurasi tinjauan operator</div>"
                f"<div class='insight-val'>{valid_ratio}</div></div>",
                unsafe_allow_html=True,
            )

            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric("Total insiden", len(df_filtered))
            k2.metric("Disetujui", app_f)
            k3.metric("Ditolak", rej_f)
            k4.metric("Menunggu", int((df_filtered["status_key"] == "pending").sum()))
            k5.metric("Kedaluwarsa", int((df_filtered["status_key"] == "expired").sum()))

            c_left, c_right = st.columns([1.3, 1], gap="large")
            with c_left.container(border=True):
                st.subheader("Tren pelanggaran harian")
                daily = (
                    df_filtered.groupby(["tanggal", "status"])
                    .size()
                    .reset_index(name="jumlah")
                    .sort_values("tanggal")
                )
                daily["tanggal_iso"] = pd.to_datetime(daily["tanggal"]).dt.strftime("%Y-%m-%d")
                daily["tanggal_str"] = pd.to_datetime(daily["tanggal"]).dt.strftime("%d %b %Y")
                chart_daily = (
                    alt.Chart(daily)
                    .mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2, size=22)
                    .encode(
                        x=alt.X(
                            "tanggal_str:N",
                            title="Tanggal",
                            sort=alt.EncodingSortField(field="tanggal_iso", order="ascending"),
                        ),
                        y=alt.Y("jumlah:Q", title="Jumlah kejadian", axis=alt.Axis(tickCount=5)),
                        color=alt.Color(
                            "status:N",
                            title="Status",
                            scale=alt.Scale(
                                domain=list(STATUS_COLORS.keys()),
                                range=list(STATUS_COLORS.values()),
                            ),
                        ),
                        tooltip=["tanggal_str:N", "status:N", "jumlah:Q"],
                    )
                    .properties(height=280)
                )
                st.altair_chart(_style_chart(chart_daily), use_container_width=True)

            with c_right.container(border=True):
                st.subheader("Proporsi jenis pelanggaran")
                if exploded:
                    v_counts = pd.Series(exploded).value_counts().reset_index()
                    v_counts.columns = ["jenis", "jumlah"]
                    v_counts["grup"] = "Total"
                    v_counts["persen"] = (v_counts["jumlah"] / v_counts["jumlah"].sum() * 100).round(1)
                    chart_type = (
                        alt.Chart(v_counts)
                        .mark_bar(size=28)
                        .encode(
                            x=alt.X("jumlah:Q", stack="normalize", title="Proporsi", axis=alt.Axis(format="%", tickCount=4)),
                            y=alt.Y("grup:N", title=None, axis=None),
                            color=alt.Color(
                                "jenis:N",
                                title="Jenis pelanggaran",
                                scale=alt.Scale(range=["#1e40af", "#60a5fa", "#94a3b8"]),
                            ),
                            tooltip=["jenis:N", "jumlah:Q", alt.Tooltip("persen:Q", title="Persentase (%)")],
                        )
                        .properties(height=120)
                    )
                    st.altair_chart(_style_chart(chart_type), use_container_width=True)
                    st.dataframe(
                        v_counts[["jenis", "jumlah", "persen"]].rename(
                            columns={"jenis": "Jenis pelanggaran", "jumlah": "Jumlah", "persen": "Persen (%)"}
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.caption("Tidak ada rincian jenis pelanggaran.")

            c_bot1, c_bot2 = st.columns([1.3, 1], gap="large")
            with c_bot1.container(border=True):
                st.subheader("Distribusi jam rawan (WIB)")
                hour_counts = df_filtered.groupby("jam").size().reindex(range(24), fill_value=0).reset_index()
                hour_counts.columns = ["jam", "jumlah"]
                hour_counts["jam_label"] = hour_counts["jam"].map(lambda h: f"{h:02d}:00")
                chart_hour = (
                    alt.Chart(hour_counts)
                    .mark_line(color="#1e40af", strokeWidth=2, point=False)
                    .encode(
                        x=alt.X("jam_label:N", title="Jam (WIB)", sort=None),
                        y=alt.Y("jumlah:Q", title="Jumlah deteksi", axis=alt.Axis(tickCount=5)),
                        tooltip=["jam_label:N", "jumlah:Q"],
                    )
                    .properties(height=250)
                )
                st.altair_chart(_style_chart(chart_hour), use_container_width=True)

            with c_bot2.container(border=True):
                st.subheader("Ringkasan status tinjauan")
                st_counts = df_filtered["status"].value_counts().reset_index()
                st_counts.columns = ["status", "jumlah"]
                chart_status = (
                    alt.Chart(st_counts)
                    .mark_bar(cornerRadiusTopRight=2, cornerRadiusBottomRight=2, size=20)
                    .encode(
                        y=alt.Y("status:N", sort="-x", title=None),
                        x=alt.X("jumlah:Q", title="Jumlah", axis=alt.Axis(tickCount=5)),
                        color=alt.Color(
                            "status:N",
                            legend=None,
                            scale=alt.Scale(
                                domain=list(STATUS_COLORS.keys()),
                                range=list(STATUS_COLORS.values()),
                            ),
                        ),
                        tooltip=["status:N", "jumlah:Q"],
                    )
                    .properties(height=250)
                )
                st.altair_chart(_style_chart(chart_status), use_container_width=True)

            with st.expander(f"Pratinjau tabel laporan ({len(export_df)} baris)"):
                st.dataframe(export_df, use_container_width=True, hide_index=True)

# ====== TAB RIWAYAT BUKTI ======
with history_tab:
    if df_all.empty:
        st.info("Belum ada bukti pelanggaran tersimpan.")
    else:
        f1, f2, f3, f4 = st.columns([2.5, 1.4, 1.4, 0.7], vertical_alignment="center")
        selected_status = f1.radio(
            "Status bukti",
            ["Semua", "Menunggu", "Disetujui", "Ditolak", "Kedaluwarsa", "Error"],
            horizontal=True,
            label_visibility="collapsed",
        )
        violation_filter = f2.selectbox(
            "Jenis pelanggaran",
            ["Semua jenis"] + list(config.VIOLATION_CLASSES.values()),
            label_visibility="collapsed",
        )
        query = f3.text_input("Cari bukti", placeholder="Cari ID, jenis, atau caption...", label_visibility="collapsed")
        cards_per_row = f4.selectbox("Kolom", [3, 2, 4], label_visibility="collapsed")

        shown = df_all.copy()
        if selected_status != "Semua":
            shown = shown[shown["status"] == selected_status]
        if violation_filter != "Semua jenis":
            shown = shown[shown["jenis"].str.contains(violation_filter, case=False, na=False)]
        if query:
            mask = (
                shown["jenis"].str.contains(query, case=False, na=False)
                | shown["id"].str.contains(query, case=False, na=False)
                | shown["caption"].str.contains(query, case=False, na=False)
            )
            shown = shown[mask]

        pending_shown = shown[shown["status_key"] == "pending"]
        if not pending_shown.empty:
            ba1, ba2, _ = st.columns([1.4, 1.4, 3.2], vertical_alignment="center")
            if ba1.button(f"Setujui semua menunggu ({len(pending_shown)})", use_container_width=True):
                for pid in pending_shown["id"]:
                    _decide_local(pid, True)
                st.toast(f"{len(pending_shown)} bukti disetujui.")
                st.rerun()
            if ba2.button(f"Tolak semua menunggu ({len(pending_shown)})", use_container_width=True):
                for pid in pending_shown["id"]:
                    _decide_local(pid, False)
                st.toast(f"{len(pending_shown)} bukti ditolak.")
                st.rerun()

        max_cards = 24
        if len(shown) > max_cards:
            show_all = st.toggle(f"Tampilkan semua ({len(shown)} bukti)", value=False)
            display_df = shown if show_all else shown.head(max_cards)
        else:
            display_df = shown

        if display_df.empty:
            st.warning("Tidak ada bukti yang sesuai filter.")
        else:
            for start in range(0, len(display_df), cards_per_row):
                cols = st.columns(cards_per_row, gap="medium")
                for col, (_, row) in zip(cols, display_df.iloc[start : start + cards_per_row].iterrows()):
                    with col.container(border=True):
                        if isinstance(row["image"], str) and os.path.exists(row["image"]):
                            st.image(row["image"], use_container_width=True)
                        else:
                            st.caption("File gambar tidak tersedia atau sudah dibersihkan.")

                        st.markdown(f"**{row['jenis']}**")
                        badge_cls = f"badge-{row['status_key']}" if row["status_key"] in STATUS_LABEL else "badge-expired"
                        st.markdown(
                            f"<div class='meta-line'>"
                            f"<span class='badge {badge_cls}'>{row['status']}</span>"
                            f"<span>{row['waktu'].strftime('%d %b %Y %H:%M')}</span>"
                            f"<code class='meta-id'>{row['id']}</code>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

                        if row["status_key"] == "pending":
                            b1, b2, b3 = st.columns(3)
                            if b1.button("Setujui", key=f"app_{row['id']}", use_container_width=True):
                                _decide_local(row["id"], True)
                                st.toast(f"Bukti {row['id']} disetujui.")
                                st.rerun()
                            if b2.button("Tolak", key=f"rej_{row['id']}", use_container_width=True):
                                _decide_local(row["id"], False)
                                st.toast(f"Bukti {row['id']} ditolak.")
                                st.rerun()
                            if b3.button("Detail", key=f"det_{row['id']}", use_container_width=True):
                                _show_detail_dialog(row.to_dict())
                        else:
                            if st.button("Lihat detail", key=f"det_{row['id']}", use_container_width=True):
                                _show_detail_dialog(row.to_dict())

        st.caption(f"Menampilkan {len(display_df)} dari {len(shown)} bukti terfilter (total {len(df_all)} bukti).")
