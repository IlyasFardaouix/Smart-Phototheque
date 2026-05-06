from __future__ import annotations

from pathlib import Path
import tempfile
import base64

import streamlit as st

from phototheque.config import load_settings
from phototheque.db import get_connection, init_db
from phototheque.pipeline.ai import AIEngines
from phototheque.pipeline.indexer import index_folder
from phototheque.search.engine import (
    count_images,
    get_latest_images,
    search_by_keyword,
    search_by_visual_similarity,
)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Phototheque Intelligente",
    page_icon="🖼️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Fonts & base ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Background ── */
.stApp {
    background: #0f1117;
    color: #e2e8f0;
}

/* ── Hide default streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1f2e 0%, #0f1117 100%);
    border-right: 1px solid #2d3748;
}
[data-testid="stSidebar"] * { color: #cbd5e0 !important; }

/* ── Hero header ── */
.hero {
    background: linear-gradient(135deg, #1a365d 0%, #2d3748 50%, #1a202c 100%);
    border: 1px solid #2d3748;
    border-radius: 16px;
    padding: 32px 40px;
    margin-bottom: 28px;
    display: flex;
    align-items: center;
    gap: 20px;
}
.hero-logo {
    width: 72px;
    height: 72px;
    object-fit: cover;
    border-radius: 14px;
    background: #ffffff;
    padding: 0;
    border: 1px solid rgba(255, 255, 255, 0.5);
    box-shadow: 0 8px 18px rgba(0, 0, 0, 0.35), 0 0 0 2px rgba(66, 153, 225, 0.35);
    overflow: hidden;
}
.hero-icon { font-size: 52px; line-height: 1; }
.hero-title {
    font-size: 28px;
    font-weight: 700;
    color: #fff;
    margin: 0 0 4px 0;
    letter-spacing: -0.5px;
}
.hero-sub { font-size: 14px; color: #718096; margin: 0; }

/* ── Metric cards ── */
.metric-row { display: flex; gap: 16px; margin-bottom: 28px; }
.metric-card {
    flex: 1;
    background: #1a202c;
    border: 1px solid #2d3748;
    border-radius: 12px;
    padding: 20px 24px;
    transition: border-color .2s;
}
.metric-card:hover { border-color: #4299e1; }
.metric-label { font-size: 12px; font-weight: 500; color: #718096; text-transform: uppercase; letter-spacing: .8px; margin-bottom: 8px; }
.metric-value { font-size: 32px; font-weight: 700; color: #fff; }
.metric-accent-blue  .metric-value { color: #63b3ed; }
.metric-accent-green .metric-value { color: #68d391; }
.metric-accent-purple .metric-value { color: #b794f4; }

/* ── Tab strip ── */
[data-testid="stTabs"] [role="tablist"] {
    background: #1a202c;
    border-radius: 10px;
    padding: 4px;
    gap: 4px;
    border: 1px solid #2d3748;
    margin-bottom: 24px;
}
[data-testid="stTabs"] button[role="tab"] {
    border-radius: 8px !important;
    font-weight: 500 !important;
    color: #718096 !important;
    border: none !important;
    padding: 8px 20px !important;
    transition: all .2s !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    background: #2b6cb0 !important;
    color: #fff !important;
}
[data-testid="stTabs"] button[role="tab"]:hover { color: #e2e8f0 !important; }

/* ── Inputs ── */
[data-testid="stTextInput"] input,
[data-testid="stSelectbox"] select {
    background: #1a202c !important;
    border: 1px solid #2d3748 !important;
    border-radius: 8px !important;
    color: #e2e8f0 !important;
}
[data-testid="stTextInput"] input:focus {
    border-color: #4299e1 !important;
    box-shadow: 0 0 0 3px rgba(66,153,225,.15) !important;
}

/* ── Primary button ── */
[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #2b6cb0, #4299e1) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    letter-spacing: .3px !important;
    padding: 10px 28px !important;
    transition: opacity .2s !important;
}
[data-testid="stButton"] button[kind="primary"]:hover { opacity: .88 !important; }
[data-testid="stButton"] button[kind="secondary"] {
    background: #1a202c !important;
    border: 1px solid #2d3748 !important;
    border-radius: 8px !important;
    color: #e2e8f0 !important;
}

/* ── Image cards ── */
.img-card {
    background: #1a202c;
    border: 1px solid #2d3748;
    border-radius: 12px;
    overflow: hidden;
    transition: transform .2s, border-color .2s, box-shadow .2s;
    margin-bottom: 16px;
}
.img-card:hover {
    transform: translateY(-3px);
    border-color: #4299e1;
    box-shadow: 0 8px 25px rgba(66,153,225,.18);
}
.img-card-body { padding: 10px 12px; }
.img-card-name {
    font-size: 12px;
    font-weight: 600;
    color: #e2e8f0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    margin-bottom: 6px;
}
.img-card-tags { display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 6px; }
.tag-badge {
    font-size: 10px;
    font-weight: 500;
    background: rgba(66,153,225,.18);
    color: #90cdf4;
    border: 1px solid rgba(66,153,225,.3);
    border-radius: 4px;
    padding: 2px 7px;
}
.img-card-ocr {
    font-size: 11px;
    color: #718096;
    line-height: 1.4;
}
.score-badge {
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    background: rgba(104,211,145,.15);
    color: #68d391;
    border: 1px solid rgba(104,211,145,.3);
    border-radius: 4px;
    padding: 2px 8px;
    margin-top: 4px;
}

/* ── Section titles ── */
.section-title {
    font-size: 18px;
    font-weight: 600;
    color: #e2e8f0;
    margin: 0 0 4px 0;
}
.section-sub { font-size: 13px; color: #718096; margin: 0 0 20px 0; }

/* ── Info box ── */
.info-box {
    background: rgba(66,153,225,.08);
    border: 1px solid rgba(66,153,225,.25);
    border-radius: 10px;
    padding: 14px 18px;
    font-size: 13px;
    color: #90cdf4;
    margin-bottom: 20px;
}

/* ── Stats box (indexation result) ── */
.stats-grid { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 16px; }
.stat-item {
    background: #1a202c;
    border: 1px solid #2d3748;
    border-radius: 10px;
    padding: 14px 20px;
    min-width: 140px;
    text-align: center;
}
.stat-item-val { font-size: 28px; font-weight: 700; color: #63b3ed; }
.stat-item-lbl { font-size: 11px; color: #718096; margin-top: 2px; }

/* ── Spinner override ── */
[data-testid="stSpinner"] > div { border-top-color: #4299e1 !important; }

/* ── Slider ── */
[data-testid="stSlider"] [role="slider"] { background: #4299e1 !important; }
</style>
""", unsafe_allow_html=True)

# ── Init ─────────────────────────────────────────────────────────────────────
settings = load_settings()
init_db(settings.database_path)
conn = get_connection(settings.database_path)
ai = AIEngines(settings)
total_images = count_images(conn)

def _load_logo_data_url(path: Path) -> str | None:
    if not path.exists():
        return None
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"

logo_path = Path(__file__).resolve().parent / "logo ministere" / "logo.png"
logo_data_url = _load_logo_data_url(logo_path)

# ── Hero ──────────────────────────────────────────────────────────────────────
hero_icon_html = (
        f'<img class="hero-logo" src="{logo_data_url}" alt="Logo ministere" />'
        if logo_data_url
        else '<div class="hero-icon">🖼️</div>'
)

st.markdown(f"""
<div class="hero">
    {hero_icon_html}
    <div>
        <p class="hero-title">Phototheque Intelligente — MAPMDREF</p>
        <p class="hero-sub">Indexation IA (CLIP · OCR · Embeddings) · Recherche texte & similarite visuelle</p>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Metric cards ─────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="metric-row">
  <div class="metric-card metric-accent-blue">
    <div class="metric-label">📸 Images indexees</div>
    <div class="metric-value">{total_images}</div>
  </div>
  <div class="metric-card metric-accent-green">
    <div class="metric-label">📁 Dossier images</div>
    <div class="metric-value" style="font-size:15px;margin-top:6px">{settings.images_dir}</div>
  </div>
  <div class="metric-card metric-accent-purple">
    <div class="metric-label">🗄️ Base SQLite</div>
    <div class="metric-value" style="font-size:15px;margin-top:6px">{settings.database_path}</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    st.markdown("---")
    st.markdown("**Dossier images**")
    st.code(str(settings.images_dir), language=None)
    st.markdown("**Base de donnees**")
    st.code(str(settings.database_path), language=None)
    st.markdown("---")
    st.markdown("**Options IA**")
    clip_col, clip_val = st.columns([2, 1])
    clip_col.markdown("CLIP")
    clip_val.markdown("✅" if settings.clip_enabled else "❌")
    ocr_col, ocr_val = st.columns([2, 1])
    ocr_col.markdown("OCR")
    ocr_val.markdown("✅" if settings.ocr_enabled else "❌")
    emb_col, emb_val = st.columns([2, 1])
    emb_col.markdown("Embeddings")
    emb_val.markdown("✅" if settings.embedding_enabled else "❌")
    st.markdown("---")
    st.markdown(f"<span style='font-size:12px;color:#718096'>Modele CLIP:<br>{settings.clip_model_name}</span>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
index_tab, text_tab, visual_tab, browse_tab = st.tabs([
    "⚡ Indexation",
    "🔍 Recherche texte",
    "👁️ Recherche visuelle",
    "🗂️ Exploration",
])


# ── Helper: render image grid ─────────────────────────────────────────────────
def _render_grid(items: list, cols: int = 4, show_score: bool = False) -> None:
    columns = st.columns(cols)
    for idx, item in enumerate(items):
        with columns[idx % cols]:
            path = item["file_path"]
            st.markdown('<div class="img-card">', unsafe_allow_html=True)
            if Path(path).exists():
                st.image(path, width="stretch")
            tags = item.get("tags", [])
            badges = "".join(f'<span class="tag-badge">{t}</span>' for t in tags)
            score_html = ""
            if show_score and item.get("similarity") is not None:
                score_html = f'<div><span class="score-badge">score {item["similarity"]:.3f}</span></div>'
            ocr_html = ""
            if item.get("ocr_text"):
                snippet = item["ocr_text"][:100] + ("…" if len(item["ocr_text"]) > 100 else "")
                ocr_html = f'<div class="img-card-ocr">{snippet}</div>'
            st.markdown(f"""
            <div class="img-card-body">
              <div class="img-card-name">{item['file_name']}</div>
              <div class="img-card-tags">{badges if badges else '<span style="color:#4a5568;font-size:11px">Sans tags</span>'}</div>
              {score_html}
              {ocr_html}
            </div>
            </div>
            """, unsafe_allow_html=True)


# ── Tab 1 : Indexation ────────────────────────────────────────────────────────
with index_tab:
    st.markdown('<p class="section-title">Indexation du dossier</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-sub">Scanne les images, supprime les doublons, puis applique CLIP · OCR · Embeddings.</p>', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="info-box">
      📂 Dossier cible : <strong>{settings.images_dir}</strong><br>
      Cette operation peut prendre plusieurs minutes selon le nombre d'images.
    </div>
    """, unsafe_allow_html=True)

    if st.button("⚡  Lancer l'indexation", type="primary"):
        with st.spinner("Indexation en cours…"):
            stats = index_folder(settings.images_dir, conn, ai)
        st.success("✅ Indexation terminee avec succes !")
        st.markdown(f"""
        <div class="stats-grid">
          <div class="stat-item"><div class="stat-item-val">{stats['scanned']}</div><div class="stat-item-lbl">Images scannees</div></div>
          <div class="stat-item"><div class="stat-item-val" style="color:#fc8181">{stats['duplicates_removed']}</div><div class="stat-item-lbl">Doublons supprimes</div></div>
          <div class="stat-item"><div class="stat-item-val" style="color:#68d391">{stats['indexed']}</div><div class="stat-item-lbl">Nouvellement indexees</div></div>
          <div class="stat-item"><div class="stat-item-val" style="color:#f6ad55">{stats['already_indexed']}</div><div class="stat-item-lbl">Deja indexees</div></div>
          <div class="stat-item"><div class="stat-item-val" style="color:#fc8181">{stats['errors']}</div><div class="stat-item-lbl">Erreurs</div></div>
        </div>
        """, unsafe_allow_html=True)


# ── Tab 2 : Recherche texte ───────────────────────────────────────────────────
with text_tab:
    st.markdown('<p class="section-title">Recherche par mot-cle</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-sub">Cherche dans les noms de fichiers, tags CLIP, texte OCR et metadonnees EXIF.</p>', unsafe_allow_html=True)

    c1, c2 = st.columns([3, 1])
    with c1:
        query = st.text_input("Recherche", placeholder="Ex: irrigation, reunion, tracteur, Marrakech…", label_visibility="collapsed")
    with c2:
        limit = st.slider("Max resultats", min_value=5, max_value=100, value=24, label_visibility="visible")

    if query:
        results = search_by_keyword(conn, query, limit=limit)
        if results:
            st.markdown(f'<div class="info-box">🔍 <strong>{len(results)}</strong> resultat(s) pour « {query} »</div>', unsafe_allow_html=True)
            _render_grid(results, cols=4)
        else:
            st.markdown('<div class="info-box" style="border-color:rgba(252,129,74,.3);color:#feb2a8">Aucun resultat pour cette recherche.</div>', unsafe_allow_html=True)


# ── Tab 3 : Recherche visuelle ────────────────────────────────────────────────
with visual_tab:
    st.markdown('<p class="section-title">Recherche par similarite visuelle</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-sub">Televerse une image requete — le moteur trouve les photos les plus proches par embedding EfficientNetB7.</p>', unsafe_allow_html=True)

    up_col, param_col = st.columns([2, 1])
    with up_col:
        up = st.file_uploader("Image requete", type=["jpg", "jpeg", "png", "bmp", "webp", "tiff"], label_visibility="collapsed")
    with param_col:
        top_k = st.slider("Top K resultats", min_value=5, max_value=50, value=20)

    if up is not None:
        prev_col, btn_col = st.columns([1, 3])
        with prev_col:
            st.image(up, caption="Image requete", width="stretch")
        with btn_col:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🔍  Trouver les images similaires", type="primary"):
                with tempfile.NamedTemporaryFile(delete=False, suffix=Path(up.name).suffix) as tmp:
                    tmp.write(up.getvalue())
                    tmp_path = Path(tmp.name)
                with st.spinner("Calcul des similarites cosinus…"):
                    matches = search_by_visual_similarity(conn, tmp_path, ai, top_k=top_k)
                if not matches:
                    st.markdown('<div class="info-box" style="border-color:rgba(252,129,74,.3);color:#feb2a8">Aucun resultat. Verifie que les embeddings sont actives et que des images sont indexees.</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="info-box">👁️ <strong>{len(matches)}</strong> image(s) similaire(s) trouvee(s)</div>', unsafe_allow_html=True)
                    _render_grid(matches, cols=4, show_score=True)


# ── Tab 4 : Exploration ───────────────────────────────────────────────────────
with browse_tab:
    st.markdown('<p class="section-title">Dernieres images indexees</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-sub">Les 40 images les plus recemment ajoutees a la base.</p>', unsafe_allow_html=True)

    latest = get_latest_images(conn, limit=40)
    if latest:
        _render_grid(latest, cols=5)
    else:
        st.markdown('<div class="info-box">Aucune image indexee pour le moment. Lance l\'indexation d\'abord.</div>', unsafe_allow_html=True)
