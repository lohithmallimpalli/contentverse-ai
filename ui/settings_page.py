"""Settings & Deployment Diagnostics page for ContentVerse AI."""

from __future__ import annotations

import importlib.util
import sys

import pandas as pd
import streamlit as st

from config.settings import Settings
from core.llm import check_model_modality_support, verify_gemini_connectivity
from ui.components import render_html, render_section_header, status_pill_html

REQUIRED_PACKAGES = [
    ("streamlit", "Streamlit UI framework"),
    ("langchain", "LangChain orchestration"),
    ("langchain_google_genai", "Google Gemini integration"),
    ("langgraph", "LangGraph agent workflow"),
    ("PIL", "Pillow image processing"),
    ("gtts", "gTTS Text-to-Speech"),
    ("ddgs", "DuckDuckGo Search (ddgs)"),
    ("plotly", "Plotly charts"),
    ("pandas", "Pandas tables"),
    ("pydantic", "Pydantic v2 schemas"),
    ("dotenv", "python-dotenv config"),
]


def render_settings_page(settings: Settings, gemini_ready: bool, gemini_msg: str) -> None:
    """Render safe runtime configuration, model compatibility checks, and cloud secrets guide."""
    c1, c2 = st.columns([1.2, 1.0], gap="large")

    with c1:
        render_section_header("Model & Modality Configuration", "Keys are never displayed")
        v_ok, v_msg = check_model_modality_support(settings.gemini_vision_model, "vision")
        a_ok, a_msg = check_model_modality_support(settings.gemini_audio_model, "audio")

        render_html(
            f'<div class="cv-card" style="margin-bottom:0.85rem;">'
            f'<div class="cv-status-row"><span>Gemini API Key</span>'
            f'{status_pill_html("ready", "CONFIGURED") if gemini_ready else status_pill_html("error", "MISSING")}</div>'
            f'<div class="cv-status-row"><span>Credential Source</span><strong>{settings.api_key_source}</strong></div>'
            f'<div class="cv-status-row"><span>Agent Model</span><strong>{settings.gemini_model}</strong></div>'
            f'<div class="cv-status-row"><span>Vision Model</span><strong>{settings.gemini_vision_model}</strong></div>'
            f'<div class="cv-status-row"><span>Audio STT Model</span><strong>{settings.gemini_audio_model}</strong></div>'
            f'<div class="cv-status-row"><span>Content Model</span><strong>{settings.gemini_content_model}</strong></div>'
            f'<div class="cv-status-row"><span>Temperature</span><strong>{settings.gemini_temperature}</strong></div>'
            f'<div class="cv-status-row"><span>Search Provider</span><strong>{settings.search_provider.upper()}</strong></div>'
            f'<div class="cv-status-row"><span>Tavily Key</span>'
            f'{status_pill_html("ready", "SET") if settings.has_tavily_api_key else status_pill_html("neutral", "OPTIONAL")}</div>'
            f'<div class="cv-status-row"><span>Max Iterations</span><strong>{settings.agent_max_iterations}</strong></div>'
            f'</div>'
        )

        st.markdown(f"- **Vision Check:** {v_msg}" if v_ok else f"- **Vision Warning:** {v_msg}")
        st.markdown(f"- **Audio Check:** {a_msg}" if a_ok else f"- **Audio Warning:** {a_msg}")

        if st.button("Test Live Gemini Connectivity", type="primary", key="settings_ping_btn", width="stretch"):
            with st.spinner(f"Testing connection to {settings.gemini_model}…"):
                ok, msg = verify_gemini_connectivity(settings)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

        st.markdown("")
        render_section_header("Runtime Dependencies", f"Python {sys.version.split()[0]}")
        dep_rows = []
        for mod, desc in REQUIRED_PACKAGES:
            available = importlib.util.find_spec(mod) is not None
            dep_rows.append(
                {
                    "Module": mod,
                    "Purpose": desc,
                    "Status": "INSTALLED" if available else "MISSING",
                }
            )
        st.dataframe(pd.DataFrame(dep_rows), hide_index=True, width="stretch", height=320)

    with c2:
        render_section_header("Streamlit Cloud Secrets Guide", "No local files needed")
        st.markdown(
            "When deploying **ContentVerse AI** to **Streamlit Community Cloud**, never commit `.env` to GitHub. "
            "Instead, open **App Settings → Secrets** in Streamlit Cloud and paste:"
        )
        st.code(
            'GEMINI_API_KEY = "your_actual_gemini_api_key"\n'
            'GEMINI_MODEL = "gemini-3.5-flash-lite"\n'
            '# Optional overrides:\n'
            '# GEMINI_VISION_MODEL = "gemini-3.5-flash-lite"\n'
            '# GEMINI_AUDIO_MODEL = "gemini-3.5-flash-lite"\n'
            '# GEMINI_CONTENT_MODEL = "gemini-3.5-flash-lite"\n'
            'SEARCH_PROVIDER = "duckduckgo"\n'
            '# TAVILY_API_KEY = ""\n',
            language="toml",
        )
        st.info(
            "Local development reads from `.env` automatically; deployed Streamlit Cloud reads "
            "from `st.secrets` automatically through `config/settings.py`."
        )

        st.markdown("")
        render_section_header("Storage & Safety Paths", "Relative & portable")
        render_html(
            f'<div class="cv-card">'
            f'<div class="cv-status-row"><span>Trace Log</span><strong>{settings.trace_log_path.name}</strong></div>'
            f'<div class="cv-status-row"><span>Eval Dataset</span><strong>{settings.evaluation_dataset_path.name}</strong></div>'
            f'<div class="cv-status-row"><span>Eval Output Dir</span><strong>{settings.evaluation_results_dir.name}/</strong></div>'
            f'<div class="cv-status-row"><span>Secret Redaction</span>{status_pill_html("success", "ACTIVE")}</div>'
            f'<div class="cv-status-row"><span>Upload Storage</span>{status_pill_html("success", "IN-MEMORY")}</div>'
            f'</div>'
        )
        st.caption(gemini_msg)
