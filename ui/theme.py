"""Open-Paper Editorial Studio dual-theme (Light & Dark) for ContentVerse AI.

Composition inspired by warm illustrated print publications — with 100% original
ContentVerse AI identity:
- Light ("Warm Newsprint"): #F7F5F0 paper, #181715 ink, Forest Emerald #14534B,
  Burnt Terracotta #C9512C, Ochre Gold #C58F21.
- Dark ("Evening Press"):   #121311 charcoal, #F4F1EA ink, Soft Sage #4DB3A4,
  Warm Terracotta #EA7652, Burnished Gold #E5B44B.
"""

from __future__ import annotations

import streamlit as st

LIGHT_PALETTE = {
    "mode": "light",
    "bg": "#F7F5F0",
    "bg_subtle": "#EEEAE0",
    "surface": "#FFFFFF",
    "surface_alt": "#FAF8F4",
    "header_bg": "rgba(247, 245, 240, 0.92)",
    "text": "#181715",
    "text_soft": "#4A4842",
    "muted": "#727069",
    "border": "#E1DCD0",
    "border_strong": "#C8C1B2",
    "accent": "#14534B",
    "accent_hover": "#0F3F39",
    "accent_soft": "rgba(20, 83, 75, 0.09)",
    "accent_text": "#14534B",
    "accent_2": "#C9512C",
    "accent_2_soft": "rgba(201, 81, 44, 0.10)",
    "accent_2_text": "#A63E1E",
    "gold": "#C58F21",
    "gold_soft": "rgba(197, 143, 33, 0.13)",
    "danger": "#B42318",
    "danger_soft": "rgba(180, 35, 24, 0.09)",
    "danger_text": "#912018",
    "nav_active_bg": "#14534B",
    "nav_active_text": "#FFFFFF",
    "nav_active_bar": "#C58F21",
    "btn_primary_bg": "#14534B",
    "btn_primary_hover": "#0F3F39",
    "btn_primary_text": "#FFFFFF",
    "shadow_sm": "0 1px 2px rgba(24, 23, 21, 0.04)",
    "shadow_md": "0 10px 26px -12px rgba(20, 83, 75, 0.16)",
    "plot_bg": "rgba(255, 255, 255, 0.92)",
    "plot_grid": "rgba(24, 23, 21, 0.07)",
    "wave_bg": "#181715",
    "wave_text": "#F2EFE8",
    "input_bg": "#FFFFFF",
}

DARK_PALETTE = {
    "mode": "dark",
    "bg": "#121311",
    "bg_subtle": "#1A1B18",
    "surface": "#1C1E1A",
    "surface_alt": "#232620",
    "header_bg": "rgba(18, 19, 17, 0.92)",
    "text": "#F4F1EA",
    "text_soft": "#C9C5BB",
    "muted": "#8F8D84",
    "border": "rgba(244, 241, 234, 0.10)",
    "border_strong": "rgba(244, 241, 234, 0.20)",
    "accent": "#4DB3A4",
    "accent_hover": "#67C6B8",
    "accent_soft": "rgba(77, 179, 164, 0.15)",
    "accent_text": "#7AD4C6",
    "accent_2": "#EA7652",
    "accent_2_soft": "rgba(234, 118, 82, 0.16)",
    "accent_2_text": "#F7A186",
    "gold": "#E5B44B",
    "gold_soft": "rgba(229, 180, 75, 0.16)",
    "danger": "#F97066",
    "danger_soft": "rgba(249, 112, 102, 0.14)",
    "danger_text": "#FDA29B",
    "nav_active_bg": "rgba(77, 179, 164, 0.18)",
    "nav_active_text": "#F4F1EA",
    "nav_active_bar": "#E5B44B",
    "btn_primary_bg": "#14534B",
    "btn_primary_hover": "#1D6E63",
    "btn_primary_text": "#FFFFFF",
    "shadow_sm": "0 1px 2px rgba(0, 0, 0, 0.35)",
    "shadow_md": "0 12px 28px -12px rgba(0, 0, 0, 0.65)",
    "plot_bg": "rgba(28, 30, 26, 0.88)",
    "plot_grid": "rgba(244, 241, 234, 0.08)",
    "wave_bg": "#0B0C0A",
    "wave_text": "#E7E4DC",
    "input_bg": "#232620",
}

COLORS = LIGHT_PALETTE


def get_theme_mode() -> str:
    """Return active theme mode ('light' or 'dark') from Streamlit session state."""
    raw = str(st.session_state.get("theme_mode", "light")).strip().lower()
    return "dark" if raw == "dark" else "light"


def get_theme_palette(mode: str | None = None) -> dict[str, str]:
    """Return palette token dictionary for the requested or active theme."""
    resolved = (mode or get_theme_mode()).strip().lower()
    return DARK_PALETTE if resolved == "dark" else LIGHT_PALETTE


def _build_theme_css(p: dict[str, str]) -> str:
    is_dark = p["mode"] == "dark"
    stage_run_bg = "rgba(234,118,82,0.13)" if is_dark else "rgba(201,81,44,0.07)"
    stage_ok_bg = "rgba(77,179,164,0.12)" if is_dark else "rgba(20,83,75,0.06)"
    stage_err_bg = "rgba(249,112,102,0.12)" if is_dark else "rgba(180,35,24,0.06)"

    return f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,600;0,9..144,700;0,9..144,800;1,9..144,500&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    :root {{
        --cv-bg: {p['bg']};
        --cv-bg-subtle: {p['bg_subtle']};
        --cv-surface: {p['surface']};
        --cv-surface-alt: {p['surface_alt']};
        --cv-text: {p['text']};
        --cv-text-soft: {p['text_soft']};
        --cv-muted: {p['muted']};
        --cv-border: {p['border']};
        --cv-border-strong: {p['border_strong']};
        --cv-accent: {p['accent']};
        --cv-accent-hover: {p['accent_hover']};
        --cv-accent-soft: {p['accent_soft']};
        --cv-accent-text: {p['accent_text']};
        --cv-accent-2: {p['accent_2']};
        --cv-accent-2-soft: {p['accent_2_soft']};
        --cv-accent-2-text: {p['accent_2_text']};
        --cv-gold: {p['gold']};
        --cv-gold-soft: {p['gold_soft']};
        --cv-danger: {p['danger']};
        --cv-danger-soft: {p['danger_soft']};
        --cv-danger-text: {p['danger_text']};
        --cv-shadow-sm: {p['shadow_sm']};
        --cv-shadow-md: {p['shadow_md']};
        --cv-serif: 'Fraunces', Georgia, serif;
        --cv-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        --cv-display: 'Fraunces', Georgia, serif;
        --cv-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
    }}

    html, body, [class*="css"] {{
        font-family: var(--cv-sans);
        color: var(--cv-text);
        -webkit-font-smoothing: antialiased;
    }}

    #MainMenu, footer, div[data-testid="stDecoration"],
    .stMarkdown h1 a, .stMarkdown h2 a, .stMarkdown h3 a,
    [data-testid="stHeaderActionElements"] {{
        display: none !important;
    }}

    .stApp {{
        background-color: var(--cv-bg) !important;
        color: var(--cv-text) !important;
    }}

    .stMarkdown, .stMarkdown p, .stMarkdown li,
    .stMarkdown span:not(.cv-pill):not(.cv-pill-dot):not(.cv-stage-num):not(.cv-brand-accent):not(.cv-brand-name):not(.cv-brand-tag):not(.cv-studio-index):not(.cv-char-pill-text):not(.cv-press-badge):not(.cv-paper-dot):not(.cv-cap-dot):not(.cv-sticker-tip),
    [data-testid="stWidgetLabel"] label, [data-testid="stWidgetLabel"] p,
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
    div[data-testid="stCheckbox"] label p,
    div[data-testid="stToggle"] label p {{
        color: var(--cv-text) !important;
    }}
    [data-testid="stCaptionContainer"] p {{ color: var(--cv-muted) !important; }}

    .block-container,
    section[data-testid="stMain"] .block-container,
    div[data-testid="stMainBlockContainer"] {{
        padding-top: 3.35rem !important;
        padding-bottom: 2.8rem !important;
        padding-left: 2.6rem !important;
        padding-right: 2.6rem !important;
        max-width: 1320px !important;
    }}

    header[data-testid="stHeader"] {{
        background: {p['header_bg']} !important;
        backdrop-filter: blur(12px);
        border-bottom: 1px solid var(--cv-border);
        height: 2.7rem;
    }}
    header[data-testid="stHeader"] button,
    header[data-testid="stHeader"] span {{ color: var(--cv-text) !important; }}

    /* ---------------- Sidebar Navigation Rail ---------------- */
    section[data-testid="stSidebar"] {{
        background-color: var(--cv-surface) !important;
        border-right: 1px solid var(--cv-border) !important;
        min-width: 242px !important;
        max-width: 254px !important;
    }}
    section[data-testid="stSidebar"] .block-container,
    section[data-testid="stSidebar"] div[data-testid="stSidebarUserContent"] {{
        padding: 1rem 0.85rem 1.1rem 0.85rem !important;
    }}
    section[data-testid="stSidebar"] div.stButton {{ margin-bottom: -0.38rem !important; }}
    section[data-testid="stSidebar"] div.stButton > button {{
        width: 100% !important;
        justify-content: flex-start !important;
        text-align: left !important;
        padding: 0.46rem 0.76rem !important;
        min-height: 2.15rem !important;
        border-radius: 7px !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        box-shadow: none !important;
    }}
    section[data-testid="stSidebar"] div.stButton > button p {{
        font-size: 0.84rem !important;
        font-weight: 500 !important;
        color: var(--cv-text-soft) !important;
        text-align: left !important;
        width: 100% !important;
    }}
    section[data-testid="stSidebar"] div.stButton > button:hover {{ background: var(--cv-bg-subtle) !important; }}
    section[data-testid="stSidebar"] div.stButton > button:hover p {{ color: var(--cv-text) !important; }}
    section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
        background: {p['nav_active_bg']} !important;
        border-color: {'rgba(77,179,164,0.34)' if is_dark else p['nav_active_bg']} !important;
        box-shadow: inset 3px 0 0 {p['nav_active_bar']} !important;
    }}
    section[data-testid="stSidebar"] div.stButton > button[kind="primary"] p {{
        color: {p['nav_active_text']} !important;
        font-weight: 600 !important;
    }}

    .cv-brand {{
        display: flex;
        align-items: center;
        gap: 0.62rem;
        padding: 0.25rem 0.25rem 0.85rem 0.25rem;
        border-bottom: 1px solid var(--cv-border);
        margin-bottom: 0.8rem;
        text-decoration: none !important;
        cursor: pointer;
        border-radius: 8px;
        transition: opacity 0.15s ease, transform 0.15s ease;
    }}
    .cv-brand:hover {{
        opacity: 0.88;
        transform: translateY(-1px);
    }}
    .cv-brand-logo-wrap {{ flex-shrink: 0; display: inline-flex; align-items: center; }}
    .cv-brand-text {{ min-width: 0; display: flex; flex-direction: column; }}
    .cv-brand-name {{
        display: block;
        font-family: var(--cv-serif);
        font-size: 0.99rem;
        font-weight: 700;
        color: var(--cv-text) !important;
        letter-spacing: -0.02em;
        line-height: 1.1;
        white-space: nowrap;
    }}
    .cv-brand-name span, .cv-brand-accent {{ color: var(--cv-accent) !important; }}
    .cv-brand-tag {{
        display: block;
        font-size: 0.58rem;
        font-weight: 600;
        color: var(--cv-muted) !important;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        margin-top: 0.15rem;
        white-space: nowrap;
    }}
    .cv-nav-label {{ font-size: 0.61rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.11em; color: var(--cv-muted); padding: 0.15rem 0.5rem 0.26rem 0.5rem; }}
    .cv-sidebar-divider {{ height: 1px; background: var(--cv-border); margin: 0.9rem 0 0.65rem 0; }}
    .cv-sidebar-status {{ margin-top: 0.68rem; padding: 0.76rem 0.82rem; background: var(--cv-bg-subtle); border: 1px solid var(--cv-border); border-radius: 9px; }}
    .cv-sidebar-status-head {{ display: flex; align-items: center; justify-content: space-between; font-size: 0.61rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase; color: var(--cv-text-soft); padding-bottom: 0.38rem; margin-bottom: 0.3rem; border-bottom: 1px solid var(--cv-border); }}
    .cv-status-row {{ display: flex; align-items: center; justify-content: space-between; gap: 0.45rem; padding: 0.22rem 0; font-size: 0.72rem; color: var(--cv-muted); }}
    .cv-status-row strong {{ color: var(--cv-text); font-family: var(--cv-mono); font-size: 0.65rem; font-weight: 600; text-align: right; }}

    /* ---------------- Slim Top Header (shown on secondary pages) ---------------- */
    .cv-topbar {{ display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: 0 0 0.72rem 0; margin-bottom: 1rem; border-bottom: 1px solid var(--cv-border); flex-wrap: wrap; }}
    .cv-topbar-left {{ display: flex; align-items: center; gap: 0.68rem; }}
    .cv-topbar-icon {{ width: 32px; height: 32px; border-radius: 8px; background: var(--cv-surface); border: 1px solid var(--cv-border); display: flex; align-items: center; justify-content: center; }}
    .cv-eyebrow {{ font-size: 0.62rem; font-weight: 600; letter-spacing: 0.09em; text-transform: uppercase; color: var(--cv-muted); }}
    .cv-page-title {{ font-family: var(--cv-serif); font-size: 1.32rem; font-weight: 700; color: var(--cv-text); letter-spacing: -0.025em; line-height: 1.12; }}
    .cv-topbar-right {{ display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; }}

    /* ---------------- True Floating Clickable Stickers Around Pip ---------------- */
    .cv-orbit-stage {{
        position: relative;
        max-width: 780px;
        height: 244px;
        margin: 0.3rem auto 0 auto;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .cv-orbit-center {{
        position: relative;
        z-index: 2;
    }}
    .cv-sticker {{
        position: absolute;
        z-index: 4;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        text-decoration: none !important;
        cursor: pointer;
        transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), filter 0.2s ease;
    }}
    .cv-sticker-inner {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        animation: cv-sticker-bob 4.4s ease-in-out infinite;
    }}
    .cv-sticker:hover {{
        filter: drop-shadow(0 8px 14px rgba(24, 23, 21, 0.20));
        z-index: 10;
    }}
    .cv-sticker:hover .cv-sticker-inner {{
        transform: scale(1.16) !important;
        animation-play-state: paused;
    }}
    .cv-sticker-tip {{
        position: absolute;
        bottom: -26px;
        left: 50%;
        transform: translateX(-50%);
        white-space: nowrap;
        font-family: var(--cv-mono);
        font-size: 0.64rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        padding: 0.18rem 0.54rem;
        border-radius: 6px;
        background: {'#F4F1EA' if is_dark else '#181715'} !important;
        color: {'#181715' if is_dark else '#FAF8F3'} !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
        opacity: 0;
        pointer-events: none;
        transition: opacity 0.16s ease, bottom 0.16s ease;
    }}
    .cv-sticker:hover .cv-sticker-tip {{
        opacity: 1 !important;
        bottom: -30px;
    }}
    @keyframes cv-sticker-bob {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-6px); }}
    }}
    /* Organic floating coordinates matching playful editorial balance */
    .cv-pos-vision   {{ top: 18px;  left: 8%;  transform: rotate(-11deg); }}
    .cv-pos-chat     {{ top: 96px;  left: 16%; transform: rotate(8deg); }}
    .cv-pos-history  {{ bottom: 18px; left: 10%; transform: rotate(-8deg); }}
    .cv-pos-pipe     {{ top: 20px;  right: 10%; transform: rotate(-7deg); }}
    .cv-pos-voice    {{ top: 96px;  right: 15%; transform: rotate(9deg); }}
    .cv-pos-eval     {{ bottom: 16px; right: 9%;  transform: rotate(-6deg); }}
    .cv-delay-1 .cv-sticker-inner {{ animation-delay: 0s; }}
    .cv-delay-2 .cv-sticker-inner {{ animation-delay: 0.7s; }}
    .cv-delay-3 .cv-sticker-inner {{ animation-delay: 1.3s; }}
    .cv-delay-4 .cv-sticker-inner {{ animation-delay: 0.4s; }}
    .cv-delay-5 .cv-sticker-inner {{ animation-delay: 1.1s; }}
    .cv-delay-6 .cv-sticker-inner {{ animation-delay: 1.7s; }}
    @media (max-width: 640px) {{
        .cv-orbit-stage {{ height: 220px; }}
        .cv-pos-vision   {{ left: 2%; }}
        .cv-pos-chat     {{ left: 4%; }}
        .cv-pos-history  {{ left: 3%; }}
        .cv-pos-pipe     {{ right: 2%; }}
        .cv-pos-voice    {{ right: 4%; }}
        .cv-pos-eval     {{ right: 3%; }}
    }}

    /* ---------------- Open-Paper Editorial Press Hero ---------------- */
    .cv-press-masthead {{
        text-align: center;
        font-family: var(--cv-mono);
        font-size: 0.62rem;
        font-weight: 600;
        letter-spacing: 0.19em;
        text-transform: uppercase;
        color: var(--cv-muted);
        padding: 0.1rem 0 0.55rem 0;
        border-bottom: 1px solid var(--cv-border);
    }}
    .cv-press-bar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.62rem 0 0.68rem 0;
        border-bottom: 1.6px solid var(--cv-text);
        margin-bottom: 0.35rem;
    }}
    .cv-press-brand {{
        display: inline-flex;
        align-items: center;
        gap: 0.6rem;
    }}
    .cv-press-badge {{
        background: #14534B !important;
        color: #F7F5F0 !important;
        font-family: var(--cv-serif);
        font-size: 0.9rem;
        font-weight: 700;
        padding: 0.24rem 0.72rem;
        border-radius: 7px;
        letter-spacing: -0.01em;
    }}
    .cv-press-sub {{
        font-family: var(--cv-serif);
        font-style: italic;
        font-size: 0.95rem;
        font-weight: 500;
        color: var(--cv-text-soft);
    }}
    .cv-press-stage {{
        text-align: center;
        padding: 0.3rem 0 1.05rem 0;
    }}
    .cv-char-svg {{
        max-width: 100%;
        height: auto;
        display: block;
        margin: 0 auto;
    }}
    .cv-char-bob {{ animation: cv-char-float 3.8s ease-in-out infinite; transform-origin: 290px 120px; }}
    .cv-float-a {{ animation: cv-prop-float 4.1s ease-in-out infinite; }}
    .cv-float-b {{ animation: cv-prop-float 5.0s ease-in-out infinite 0.55s; }}
    .cv-float-c {{ animation: cv-prop-float 4.5s ease-in-out infinite 1.1s; }}
    @keyframes cv-char-float {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-4px); }} }}
    @keyframes cv-prop-float {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-6px); }} }}

    .cv-char-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        background: var(--cv-accent-soft);
        border: 1px solid {'rgba(77,179,164,0.32)' if is_dark else 'rgba(20,83,75,0.20)'};
        padding: 0.24rem 0.78rem;
        border-radius: 999px;
        margin: -0.4rem auto 0.65rem auto;
    }}
    .cv-char-pill-text {{
        font-size: 0.73rem;
        font-weight: 600;
        color: var(--cv-accent-text) !important;
    }}
    .cv-press-headline {{
        font-family: var(--cv-serif);
        font-size: 2.8rem;
        font-weight: 700;
        color: var(--cv-text);
        letter-spacing: -0.032em;
        line-height: 1.06;
        margin: 0.05rem 0 0 0;
    }}
    @media (max-width: 780px) {{ .cv-press-headline {{ font-size: 2rem; }} }}
    .cv-wavy-underline {{ display: block; margin: 0.14rem auto 0.55rem auto; }}
    .cv-press-copy {{
        font-size: 0.94rem;
        color: var(--cv-text-soft);
        max-width: 580px;
        margin: 0 auto 0.85rem auto;
        line-height: 1.5;
    }}
    .cv-paper-dots {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.65rem;
        margin-top: 0.2rem;
    }}
    .cv-paper-dot {{
        width: 5px;
        height: 5px;
        transform: rotate(45deg);
        display: inline-block;
    }}

    /* ---------------- Open-Rule Typographic KPI Strip (No Boxy Cards!) ---------------- */
    .cv-rule-kpis {{
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        border-top: 1.6px solid var(--cv-text);
        border-bottom: 1px solid var(--cv-border);
        margin: 0.4rem 0 1.25rem 0;
        padding: 0;
    }}
    @media (max-width: 820px) {{ .cv-rule-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .cv-rule-kpi {{
        padding: 0.95rem 1.25rem 0.95rem 0.9rem;
        border-right: 1px solid var(--cv-border);
    }}
    .cv-rule-kpi:first-child {{ padding-left: 0.1rem; }}
    .cv-rule-kpi:last-child {{ border-right: none; }}
    .cv-rule-val {{
        font-family: var(--cv-display);
        font-size: 2.05rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        line-height: 1.05;
        font-variant-numeric: tabular-nums;
        margin-bottom: 0.18rem;
    }}
    .cv-rule-label {{
        font-size: 0.78rem;
        color: var(--cv-text-soft);
        font-weight: 500;
    }}
    .cv-rule-sub {{
        font-family: var(--cv-mono);
        font-size: 0.65rem;
        color: var(--cv-muted);
        margin-top: 0.14rem;
    }}

    /* Generic Metric & Surface Cards (sub-pages) */
    .cv-card {{ background: var(--cv-surface); border: 1px solid var(--cv-border); border-radius: 10px; padding: 0.95rem 1.1rem; box-shadow: var(--cv-shadow-sm); }}
    .cv-metric-card {{ min-height: 102px; display: flex; flex-direction: column; justify-content: space-between; }}
    .cv-metric-accent  {{ box-shadow: inset 0 2.5px 0 var(--cv-accent), var(--cv-shadow-sm); }}
    .cv-metric-amber   {{ box-shadow: inset 0 2.5px 0 var(--cv-accent-2), var(--cv-shadow-sm); }}
    .cv-metric-neutral {{ box-shadow: inset 0 2.5px 0 var(--cv-gold), var(--cv-shadow-sm); }}
    .cv-metric-danger  {{ box-shadow: inset 0 2.5px 0 var(--cv-danger), var(--cv-shadow-sm); }}
    .cv-metric-top {{ display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; }}
    .cv-metric-label {{ font-size: 0.66rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em; color: var(--cv-muted); }}
    .cv-metric-value {{ font-family: var(--cv-serif); font-size: 1.8rem; font-weight: 700; color: var(--cv-text); font-variant-numeric: tabular-nums; line-height: 1.08; margin: 0.25rem 0 0.16rem 0; }}
    .cv-metric-sub {{ font-size: 0.72rem; color: var(--cv-muted); }}

    /* Studio Launcher Cards */
    .cv-studio-card {{ background: var(--cv-surface); border: 1px solid var(--cv-border); border-radius: 12px 12px 0 0; border-bottom: none; padding: 1rem 1.05rem 0.85rem 1.05rem; min-height: 118px; display: flex; flex-direction: column; justify-content: space-between; }}
    .cv-studio-head {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.55rem; }}
    .cv-studio-icon {{ width: 32px; height: 32px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; background: var(--cv-accent-soft); }}
    .cv-studio-index {{ font-family: var(--cv-mono); font-size: 0.65rem; font-weight: 600; color: var(--cv-muted); }}
    .cv-studio-title {{ font-family: var(--cv-serif); font-size: 1.04rem; font-weight: 700; color: var(--cv-text); margin-bottom: 0.2rem; }}
    .cv-studio-desc {{ font-size: 0.77rem; color: var(--cv-muted); line-height: 1.44; }}
    div[data-testid="stElementContainer"]:has(.cv-studio-card) {{ margin-bottom: -1rem !important; }}
    div[data-testid="stElementContainer"]:has(.cv-studio-card) + div[data-testid="stElementContainer"] button {{
        border-radius: 0 0 12px 12px !important;
        border: 1px solid var(--cv-border) !important;
        background: var(--cv-surface-alt) !important;
        font-size: 0.76rem !important;
        font-weight: 600 !important;
        color: var(--cv-accent-text) !important;
        min-height: 2.15rem !important;
        padding: 0.34rem 0.78rem !important;
        justify-content: flex-start !important;
    }}
    div[data-testid="stElementContainer"]:has(.cv-studio-card) + div[data-testid="stElementContainer"] button:hover {{
        background: var(--cv-accent-soft) !important;
        border-color: var(--cv-accent) !important;
    }}

    /* Section Header */
    .cv-section-head {{ display: flex; align-items: baseline; justify-content: space-between; gap: 0.75rem; margin: 1rem 0 0.55rem 0; padding-bottom: 0.32rem; border-bottom: 1px solid var(--cv-border); flex-wrap: wrap; }}
    .cv-section-title {{ font-family: var(--cv-serif); font-size: 1.06rem; font-weight: 700; color: var(--cv-text); }}
    .cv-section-meta {{ font-family: var(--cv-mono); font-size: 0.67rem; color: var(--cv-muted); }}

    /* Status Pills */
    .cv-pill {{ display: inline-flex; align-items: center; gap: 0.32rem; padding: 0.17rem 0.56rem; border-radius: 999px; font-size: 0.63rem; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; white-space: nowrap; border: 1px solid transparent; }}
    .cv-pill-dot {{ width: 5px; height: 5px; border-radius: 50%; display: inline-block; }}
    .cv-pill-success {{ background: var(--cv-accent-soft) !important; color: var(--cv-accent-text) !important; border-color: {'rgba(77,179,164,0.34)' if is_dark else 'rgba(20,83,75,0.24)'} !important; }}
    .cv-pill-success .cv-pill-dot {{ background: var(--cv-accent) !important; }}
    .cv-pill-error {{ background: var(--cv-danger-soft) !important; color: var(--cv-danger-text) !important; border-color: {'rgba(249,112,102,0.34)' if is_dark else 'rgba(180,35,24,0.24)'} !important; }}
    .cv-pill-error .cv-pill-dot {{ background: var(--cv-danger) !important; }}
    .cv-pill-warning {{ background: var(--cv-accent-2-soft) !important; color: var(--cv-accent-2-text) !important; border-color: {'rgba(234,118,82,0.34)' if is_dark else 'rgba(201,81,44,0.26)'} !important; }}
    .cv-pill-warning .cv-pill-dot {{ background: var(--cv-accent-2) !important; }}
    .cv-pill-ink {{ background: {'rgba(244,241,234,0.12)' if is_dark else '#181715'} !important; color: #F7F5F0 !important; border-color: {'rgba(244,241,234,0.20)' if is_dark else '#181715'} !important; }}
    .cv-pill-ink .cv-pill-dot {{ background: var(--cv-gold) !important; }}
    .cv-pill-neutral {{ background: var(--cv-bg-subtle) !important; color: var(--cv-text-soft) !important; border-color: var(--cv-border) !important; }}
    .cv-pill-neutral .cv-pill-dot {{ background: var(--cv-muted) !important; }}

    /* Voice Waveform Stage */
    .cv-waveform-stage {{ display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 1.3rem 1.2rem; border-radius: 12px; background: {p['wave_bg']}; color: {p['wave_text']}; margin-bottom: 0.85rem; border: 1px solid var(--cv-border); }}
    .cv-wave-bars {{ display: flex; align-items: center; justify-content: center; gap: 6px; height: 54px; margin: 0.45rem 0 0.6rem 0; }}
    .cv-wave-bar {{ width: 4px; border-radius: 999px; background: rgba(255,255,255,0.26); height: 12px; }}
    .cv-wave-idle .cv-wave-bar {{ animation: cv-idle-breathe 2.6s ease-in-out infinite; }}
    .cv-wave-recording .cv-wave-bar {{ background: #EA7652; animation: cv-wave-bounce 0.72s ease-in-out infinite; }}
    .cv-wave-transcribing .cv-wave-bar {{ background: #4DB3A4; animation: cv-wave-scan 1.1s ease-in-out infinite; }}
    .cv-wave-synthesizing .cv-wave-bar {{ background: #E5B44B; animation: cv-wave-scan 0.95s ease-in-out infinite; }}
    .cv-wave-playing .cv-wave-bar {{ background: linear-gradient(180deg, #E5B44B 0%, #4DB3A4 100%); animation: cv-wave-bounce 0.85s ease-in-out infinite; }}
    .cv-wave-ready .cv-wave-bar {{ background: #4DB3A4; height: 18px; }}
    @keyframes cv-idle-breathe {{ 0%, 100% {{ height: 8px; opacity: 0.35; }} 50% {{ height: 16px; opacity: 0.65; }} }}
    @keyframes cv-wave-bounce {{ 0%, 100% {{ height: 10px; }} 50% {{ height: 46px; }} }}
    @keyframes cv-wave-scan {{ 0%, 100% {{ height: 12px; opacity: 0.5; }} 50% {{ height: 34px; opacity: 1; }} }}
    .cv-wave-caption {{ font-family: var(--cv-mono); font-size: 0.69rem; letter-spacing: 0.08em; text-transform: uppercase; color: {p['wave_text']}; }}

    /* 6-Stage Pipeline Track */
    .cv-pipeline-track {{ display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 0.55rem; margin: 0.75rem 0 1.1rem 0; }}
    @media (max-width: 960px) {{ .cv-pipeline-track {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .cv-stage {{ background: var(--cv-surface); border: 1px solid var(--cv-border); border-radius: 10px; padding: 0.74rem 0.72rem; transition: all 0.2s ease; }}
    .cv-stage-pending {{ opacity: 0.72; }}
    .cv-stage-running {{ border-color: var(--cv-accent-2); background: {stage_run_bg}; animation: cv-pulse-border 1.4s ease-in-out infinite; }}
    .cv-stage-completed {{ border-color: var(--cv-accent); background: {stage_ok_bg}; }}
    .cv-stage-error {{ border-color: var(--cv-danger); background: {stage_err_bg}; }}
    @keyframes cv-pulse-border {{ 0%, 100% {{ box-shadow: 0 0 0 2px rgba(201,81,44,0.14); }} 50% {{ box-shadow: 0 0 0 4px rgba(201,81,44,0.28); }} }}
    .cv-stage-top {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.34rem; }}
    .cv-stage-num {{ font-family: var(--cv-mono); font-size: 0.65rem; font-weight: 700; padding: 0.12rem 0.4rem; border-radius: 5px; background: var(--cv-bg-subtle); color: var(--cv-text); }}
    .cv-stage-completed .cv-stage-num {{ background: var(--cv-accent); color: #FFFFFF; }}
    .cv-stage-running .cv-stage-num   {{ background: var(--cv-accent-2); color: #FFFFFF; }}
    .cv-stage-error .cv-stage-num     {{ background: var(--cv-danger); color: #FFFFFF; }}
    .cv-stage-title {{ font-size: 0.76rem; font-weight: 600; color: var(--cv-text); line-height: 1.25; }}
    .cv-stage-detail {{ font-family: var(--cv-mono); font-size: 0.64rem; color: var(--cv-muted); margin-top: 0.24rem; }}

    /* Lightbox & Empty States */
    .cv-lightbox {{ background: var(--cv-surface); border: 1px solid var(--cv-border); border-radius: 10px; padding: 0.75rem 0.95rem; margin-bottom: 0.7rem; }}
    .cv-empty-state {{ display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 1.9rem 1.4rem; border: 1px dashed var(--cv-border-strong); border-radius: 12px; background: var(--cv-surface); margin: 0.35rem 0 0.7rem 0; }}
    .cv-empty-icon-wrap {{ width: 42px; height: 42px; border-radius: 10px; background: var(--cv-accent-soft); display: flex; align-items: center; justify-content: center; }}
    .cv-empty-title {{ font-family: var(--cv-serif); font-size: 1rem; font-weight: 700; color: var(--cv-text); margin-top: 0.55rem; }}
    .cv-empty-desc {{ font-size: 0.79rem; color: var(--cv-muted); max-width: 420px; margin-top: 0.22rem; line-height: 1.5; }}

    .cv-pipe {{ display: flex; align-items: center; flex-wrap: wrap; gap: 0.4rem; margin: 0.3rem 0 0.9rem 0; }}
    .cv-pipe-node {{ background: var(--cv-surface); border: 1px solid var(--cv-border); border-radius: 6px; padding: 0.28rem 0.62rem; font-size: 0.72rem; font-weight: 500; color: var(--cv-text); }}
    .cv-pipe-arrow {{ color: var(--cv-accent-2); font-weight: 700; font-size: 0.8rem; }}
    .cv-source-card {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 0.75rem; padding: 0.65rem 0.85rem; background: var(--cv-surface); border: 1px solid var(--cv-border); border-left: 3px solid var(--cv-accent); border-radius: 8px; margin-bottom: 0.45rem; }}
    .cv-source-card a {{ color: var(--cv-accent-text); text-decoration: none; font-size: 0.82rem; font-weight: 600; }}
    .cv-source-card a:hover {{ text-decoration: underline; }}
    .cv-source-url {{ font-size: 0.68rem; color: var(--cv-muted); font-family: var(--cv-mono); margin-top: 0.12rem; word-break: break-all; }}

    /* Form Controls — crisp text & placeholders in BOTH Light and Dark mode */
    div[data-testid="stTextArea"] textarea,
    div[data-testid="stTextInput"] input,
    div[data-baseweb="select"] > div,
    div[data-baseweb="popover"] ul[role="listbox"] {{
        background: {p['input_bg']} !important;
        background-color: {p['input_bg']} !important;
        border: 1px solid var(--cv-border-strong) !important;
        border-radius: 9px !important;
        color: var(--cv-text) !important;
        -webkit-text-fill-color: var(--cv-text) !important;
        caret-color: var(--cv-accent) !important;
        font-size: 0.89rem !important;
    }}
    div[data-testid="stTextInput"] input::placeholder,
    div[data-testid="stTextArea"] textarea::placeholder {{
        color: var(--cv-muted) !important;
        -webkit-text-fill-color: var(--cv-muted) !important;
        opacity: 1 !important;
    }}
    div[data-baseweb="popover"] li[role="option"] {{
        color: var(--cv-text) !important;
        background: {p['input_bg']} !important;
    }}
    div[data-baseweb="popover"] li[role="option"]:hover,
    div[data-baseweb="popover"] li[aria-selected="true"] {{
        background: var(--cv-accent-soft) !important;
        color: var(--cv-accent-text) !important;
    }}
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] svg {{ color: var(--cv-text) !important; fill: var(--cv-text) !important; }}
    div[data-testid="stTextArea"] textarea:focus,
    div[data-testid="stTextInput"] input:focus {{ border-color: var(--cv-accent) !important; box-shadow: 0 0 0 3px var(--cv-accent-soft) !important; }}
    div[data-testid="stFileUploader"] {{ background: var(--cv-surface) !important; border: 1px dashed var(--cv-border-strong) !important; border-radius: 10px !important; padding: 0.35rem 0.55rem; }}
    div[data-testid="stFileUploader"] section,
    div[data-testid="stFileUploader"] section > div {{ background: transparent !important; color: var(--cv-text) !important; }}
    div[data-testid="stFileUploader"] small,
    div[data-testid="stFileUploader"] span {{ color: var(--cv-text-soft) !important; }}

    /* Secondary & Primary Buttons — explicit bg + inner text color across Streamlit 1.43–1.69 */
    section[data-testid="stMain"] .stButton > button,
    section[data-testid="stMain"] .stDownloadButton > button,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"],
    section[data-testid="stMain"] button[data-testid="baseButton-secondary"] {{
        border-radius: 8px !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        border: 1px solid var(--cv-border-strong) !important;
        background: {p['surface_alt']} !important;
        background-color: {p['surface_alt']} !important;
        color: var(--cv-text) !important;
        transition: all 0.14s ease !important;
    }}
    section[data-testid="stMain"] .stButton > button p,
    section[data-testid="stMain"] .stDownloadButton > button p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] span {{
        color: var(--cv-text) !important;
    }}
    section[data-testid="stMain"] .stButton > button:hover,
    section[data-testid="stMain"] .stDownloadButton > button:hover,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover {{
        border-color: var(--cv-accent) !important;
        background: var(--cv-accent-soft) !important;
        background-color: var(--cv-accent-soft) !important;
    }}
    section[data-testid="stMain"] .stButton > button[kind="primary"],
    section[data-testid="stMain"] button[data-testid="stBaseButton-primary"],
    section[data-testid="stMain"] button[data-testid="baseButton-primary"] {{
        background: {p['btn_primary_bg']} !important;
        background-color: {p['btn_primary_bg']} !important;
        border: 1px solid {p['btn_primary_bg']} !important;
        color: {p['btn_primary_text']} !important;
        font-weight: 600 !important;
    }}
    section[data-testid="stMain"] .stButton > button[kind="primary"] p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-primary"] p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-primary"] span {{
        color: {p['btn_primary_text']} !important;
    }}
    section[data-testid="stMain"] .stButton > button[kind="primary"]:hover,
    section[data-testid="stMain"] button[data-testid="stBaseButton-primary"]:hover {{
        background: {p['btn_primary_hover']} !important;
        background-color: {p['btn_primary_hover']} !important;
        border-color: {p['btn_primary_hover']} !important;
    }}
    /* Disabled buttons remain readable in Dark Mode */
    section[data-testid="stMain"] button:disabled {{
        opacity: 0.48 !important;
        cursor: not-allowed !important;
    }}

    div[data-testid="stVerticalBlockBorderWrapper"] {{ background: var(--cv-surface) !important; border-color: var(--cv-border) !important; border-radius: 12px !important; }}
    div[data-testid="stExpander"] {{ background: var(--cv-surface) !important; border: 1px solid var(--cv-border) !important; border-radius: 10px !important; }}
    div[data-testid="stExpander"] summary, div[data-testid="stExpander"] summary p {{ color: var(--cv-text) !important; }}
    button[data-baseweb="tab"] {{ font-weight: 500 !important; font-size: 0.84rem !important; color: var(--cv-muted) !important; }}
    button[data-baseweb="tab"][aria-selected="true"] {{ color: var(--cv-accent-text) !important; font-weight: 600 !important; }}
    div[data-testid="stDataFrame"] {{ border: 1px solid var(--cv-border) !important; border-radius: 10px !important; overflow: hidden; }}
    code, pre {{ font-family: var(--cv-mono) !important; }}
    .cv-eval-line {{ display: flex; align-items: center; gap: 0.65rem; flex-wrap: wrap; padding: 0.64rem 0.88rem; background: var(--cv-surface); border: 1px solid var(--cv-border); border-radius: 10px; margin-bottom: 0.45rem; font-size: 0.81rem; color: var(--cv-text); }}
    hr {{ border-color: var(--cv-border) !important; }}

    @media (prefers-reduced-motion: reduce) {{
        .cv-char-bob, .cv-float-a, .cv-float-b, .cv-float-c, .cv-wave-bar, .cv-stage-running {{ animation: none !important; }}
    }}
</style>
"""


def inject_theme(mode: str | None = None) -> None:
    """Inject the active Light or Dark ContentVerse AI CSS theme."""
    palette = get_theme_palette(mode)
    st.markdown(_build_theme_css(palette), unsafe_allow_html=True)
