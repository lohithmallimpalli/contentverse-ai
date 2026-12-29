"""ContentVerse AI — Multi-Modal AI Content Platform (Bordeaux & Brass Studio).

Extends AgentPilot AI with Vision Studio, Voice Studio, and an automated
6-stage Content Pipeline while preserving all existing agent, tool, tracing,
and evaluation modules.
"""

from __future__ import annotations

import streamlit as st

from config.settings import get_settings
from core.llm import check_gemini_readiness
from ui.components import render_sidebar_brand, render_sidebar_footer, render_top_header
from ui.overview_page import render_overview
from ui.pages import (
    render_ai_workspace,
    render_evaluation_lab,
    render_execution_traces,
)
from ui.pipeline_page import render_content_pipeline
from ui.settings_page import render_settings_page
from ui.theme import get_theme_palette, inject_theme
from ui.vision_page import render_vision_studio
from ui.voice_page import render_voice_studio

st.set_page_config(
    page_title="ContentVerse AI — Multimodal Studio",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "light"

NAV_CONFIG: dict[str, tuple[str, str]] = {
    "Overview": ("overview", "Studio Command"),
    "AI Chat Workspace": ("chat", "Autonomous Agent"),
    "Vision Studio": ("vision", "Image Intelligence"),
    "Voice Studio": ("voice", "Speech & Audio"),
    "Content Pipeline": ("pipeline", "Editorial Press"),
    "Evaluation Center": ("evaluation", "Quality & Benchmarks"),
    "Execution History": ("history", "Trace Ledger"),
    "Settings": ("settings", "Configuration"),
}
NAV_ITEMS = list(NAV_CONFIG.keys())

# Support clicking the floating studio icons orbiting Pip via URL query param
_qp_page = st.query_params.get("page")
if _qp_page in NAV_ITEMS:
    st.session_state["active_nav_page"] = _qp_page
    st.query_params.pop("page", None)

if "pending_nav_page" in st.session_state:
    pending = st.session_state.pop("pending_nav_page")
    if pending in NAV_ITEMS:
        st.session_state["active_nav_page"] = pending

if "active_nav_page" not in st.session_state or st.session_state["active_nav_page"] not in NAV_ITEMS:
    st.session_state["active_nav_page"] = "Overview"


def _navigate_to(page: str) -> None:
    if page in NAV_ITEMS:
        st.session_state["pending_nav_page"] = page
        st.rerun()


inject_theme(st.session_state["theme_mode"])
palette = get_theme_palette(st.session_state["theme_mode"])

settings = get_settings(reload_env=True)
gemini_ready, gemini_msg = check_gemini_readiness(settings)
selected_page = st.session_state["active_nav_page"]

with st.sidebar:
    render_sidebar_brand("Multimodal AI Studio")

    st.markdown('<div class="cv-nav-label">Workspace</div>', unsafe_allow_html=True)
    for page in ("Overview", "AI Chat Workspace", "Vision Studio", "Voice Studio", "Content Pipeline"):
        is_active = selected_page == page
        if st.button(
            page,
            key=f"nav_btn_{page}",
            type="primary" if is_active else "secondary",
            width="stretch",
        ):
            if not is_active:
                _navigate_to(page)

    st.markdown('<div class="cv-nav-label" style="margin-top:0.85rem;">Operations</div>', unsafe_allow_html=True)
    for page in ("Evaluation Center", "Execution History", "Settings"):
        is_active = selected_page == page
        if st.button(
            page,
            key=f"nav_btn_{page}",
            type="primary" if is_active else "secondary",
            width="stretch",
        ):
            if not is_active:
                _navigate_to(page)

    st.markdown('<div class="cv-sidebar-divider"></div>', unsafe_allow_html=True)
    is_dark = st.toggle(
        "Dark Mode",
        value=(st.session_state["theme_mode"] == "dark"),
        key="theme_toggle_switch",
    )
    desired_mode = "dark" if is_dark else "light"
    if desired_mode != st.session_state["theme_mode"]:
        st.session_state["theme_mode"] = desired_mode
        st.rerun()

    render_sidebar_footer(
        gemini_ready=gemini_ready,
        model_name=settings.gemini_model,
        search_provider=settings.search_provider,
        has_tavily=settings.has_tavily_api_key,
        execution_mode="LIVE",
    )

icon_name, section_sub = NAV_CONFIG[selected_page]
if selected_page != "Overview":
    render_top_header(
        title=selected_page,
        breadcrumb=f"ContentVerse AI  /  {section_sub}",
        gemini_ready=gemini_ready,
        model_name=settings.gemini_model,
        mode_label="LIVE",
        icon_name=icon_name,
        accent_color=palette["accent"],
    )

if selected_page == "Overview":
    render_overview(settings, gemini_ready, gemini_msg, on_navigate=_navigate_to)
elif selected_page == "AI Chat Workspace":
    render_ai_workspace(settings, gemini_ready)
elif selected_page == "Vision Studio":
    render_vision_studio(settings, gemini_ready)
elif selected_page == "Voice Studio":
    render_voice_studio(settings, gemini_ready)
elif selected_page == "Content Pipeline":
    render_content_pipeline(settings, gemini_ready)
elif selected_page == "Evaluation Center":
    render_evaluation_lab(settings, gemini_ready)
elif selected_page == "Execution History":
    render_execution_traces(settings)
else:
    render_settings_page(settings, gemini_ready, gemini_msg)
