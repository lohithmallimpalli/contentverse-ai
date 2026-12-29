# ContentVerse AI

> **Create smarter. Speak naturally. Imagine more.**

**ContentVerse AI** is a multi-modal AI content creation platform built on the **Aurora Creative Studio** design system, extending the existing **AgentPilot AI** autonomous research engine with real **Vision Studio** image understanding, cloud-compatible **Voice Studio** (speech-to-text & text-to-speech), and a real **6-stage automated Content Pipeline** — all unified inside one deployment-ready Streamlit SaaS application.

- **Live Deployment URL:** `[Add your Streamlit Community Cloud URL after deployment]`
- **Design Identity:** Aurora Creative Studio (Warm Ivory `#F8F5EF` · Electric Coral `#FF654D` · Deep Teal `#087E78` · Lime `#C7E85A` · Ink Black `#202522` · Soft Peach `#FFE1D5`)
- **Evaluation Report (Legacy Baseline):** [evaluation/EVALUATION_REPORT.md](evaluation/EVALUATION_REPORT.md)

---

## Feature Overview

| Studio / Module | Capabilities |
|---|---|
| **Overview** | Editorial hero banner, real-time KPI cards (Total Generations, Successful Executions, AI Tool Calls, Evaluation Score), quick-access studio cards, recent activity ledger, tool usage chart, and live Gemini connectivity check. |
| **AI Chat Workspace** | Preserves the complete **AgentPilot AI** LangGraph `StateGraph` autonomous agent with `web_search` (DuckDuckGo/Tavily) and safe AST `calculator`, source cards, execution timeline, Markdown export, and one-click **Listen (TTS)** playback. |
| **Vision Studio** | Upload PNG, JPG, JPEG, or WEBP images (validated in memory with Pillow), preview with metadata chips, run preset analyses (*Detailed Description*, *Extract Visible Text*, *Explain Chart or Diagram*, *Identify Objects & Elements*), and ask multi-turn follow-up questions grounded in the actual image sent to Gemini. |
| **Voice Studio** | Acoustic soundboard with dynamic state-driven waveform animation, browser microphone recording (`st.audio_input`) + audio file upload fallback, real Gemini multimodal Speech-to-Text, editable transcript with one-click **Send to AI Agent**, and cloud-ready `gTTS` Text-to-Speech (MP3 playback & download). |
| **Content Pipeline** | Automated 6-stage editorial press (*Topic Analysis* → *Content Outline* → *Main Draft* → *Quality Review* → *Grammar & Clarity* → *Final Content*) with optional live `web_search` grounding, real stage-by-stage animated tracker, copy raw Markdown, regenerate, session history, and `.md`/`.txt` downloads. |
| **Evaluation Center** | Preserves the 12-case AgentPilot benchmark with strictly separated **Live Integration** and **Mock** tabs, real Tool-Use Eval, Response Quality, and Execution Latency telemetry, Plotly category & outcome charts, plus interactive **Tool Library** testers and AI-6 persona documentation. |
| **Execution History** | Filterable audit ledger reading `logs/agent_traces.jsonl` by task type (`agent`, `vision`, `voice`, `content_pipeline`), mode, status, and keyword/ID — with secret redaction and zero raw image/audio storage. |
| **Settings** | Model configuration, vision/audio modality compatibility checks, API key source status (never exposed), live Gemini ping, runtime dependency matrix, and copy-ready **Streamlit Cloud Secrets** snippet. |

---

## Architecture Overview

```mermaid
flowchart LR
    U[User] --> UI["ContentVerse AI<br/>(Streamlit · Aurora UI)"]
    UI --> AG["AI Chat Workspace<br/>(AgentPilot LangGraph)"]
    UI --> VS["Vision Studio<br/>(Pillow + Gemini Vision)"]
    UI --> VO["Voice Studio<br/>(Gemini STT + gTTS MP3)"]
    UI --> CP["6-Stage Content Pipeline<br/>(Gemini Editorial Flow)"]
    AG --> T1["web_search<br/>(ddgs / Tavily)"]
    AG --> T2["calculator<br/>(Safe AST Parser)"]
    CP -. optional grounding .-> T1
    VO -. voice prompt .-> AG
    AG --> TR["logs/agent_traces.jsonl<br/>(Secret-Redacted Traces)"]
    VS --> TR
    VO --> TR
    CP --> TR
    TR --> EV["Evaluation Center & History"]
```

---

## Technology Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.12 |
| Agent Framework | LangChain 1.x + LangGraph 1.x |
| Multimodal LLM | Google Gemini API (`langchain-google-genai>=4.0.0`, default `gemini-3.5-flash-lite`) |
| Vision Processing | Pillow (in-memory validation, resizing, base64 data URI) |
| Voice Processing | Streamlit `st.audio_input()` + Gemini multimodal STT + pure-Python `gTTS` TTS |
| Agent Tools | `ddgs` (DuckDuckGo) / optional `tavily-python`, safe Python AST calculator |
| Frontend & Charts | Streamlit + Plotly + Pandas + Aurora Creative Studio CSS/SVG |
| Validation & Config | Pydantic v2 + `python-dotenv` + Streamlit Secrets (`st.secrets`) |
| Testing | Pytest |

---

## Project Folder Structure

```text
contentverse-ai/
├── app.py                      # Main ContentVerse AI Streamlit shell (8 studios)
├── agent.py                    # Preserved AgentPilot AI Python & CLI entrypoint
├── requirements.txt            # Compatible, cloud-ready dependencies
├── .env.example                # Safe environment variable template
├── .gitignore                  # Excludes .env, secrets.toml, logs, venv, temp media
├── .streamlit/
│   └── config.toml             # Aurora Warm Ivory light theme & server config
├── config/
│   └── settings.py             # .env + Streamlit Secrets loader & secret redaction
├── core/
│   ├── agent_executor.py       # Preserved LangGraph ReAct agent executor
│   ├── llm.py                  # Gemini factory, error classifier & modality checks
│   ├── prompts.py              # Preserved AI-6 persona & strategy
│   └── schemas.py              # Pydantic v2 schemas (backward-compatible task_type)
├── tools/
│   ├── calculator.py           # Safe AST mathematical evaluator
│   └── web_search.py           # DuckDuckGo (ddgs) & optional Tavily tool
├── services/
│   ├── vision_service.py       # Pillow validation + real Gemini vision analysis
│   ├── voice_service.py        # Gemini multimodal STT + in-memory gTTS TTS
│   └── content_pipeline.py     # Real 6-stage automated editorial pipeline
├── tracing/
│   ├── logger.py               # Thread-safe secret-redacted JSONL trace logger
│   └── trace_reader.py         # Backward-compatible trace reader & metrics
├── evaluation/
│   ├── dataset.json            # 12 structured evaluation benchmark cases
│   ├── evaluator.py            # Strictly separated Mock & Live Integration runner
│   ├── metrics.py              # Pass rate & assertion helpers
│   └── test_runner.py          # CLI evaluation runner
├── ui/
│   ├── icons.py                # Original geometric logo mark & SVG icon set
│   ├── theme.py                # Aurora Creative Studio CSS design system
│   ├── components.py           # Cards, waveform, 6-stage tracker, timeline, charts
│   ├── overview_page.py        # Editorial Overview dashboard
│   ├── vision_page.py          # Vision Studio lightbox workspace
│   ├── voice_page.py           # Voice Studio acoustic soundboard
│   ├── pipeline_page.py        # Content Pipeline newsroom press
│   ├── settings_page.py        # Diagnostics & Streamlit Cloud Secrets guide
│   └── pages.py                # AI Chat Workspace, Eval Center, History & Tools
└── tests/                      # Unit tests (agent, tools, eval, multimodal services)
```

---

## Local Installation & Running

```bash
# 1. Clone your repository
git clone https://github.com/<your-username>/contentverse-ai.git
cd contentverse-ai

# 2. Create and activate a Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=<your_key>

# 5. Run ContentVerse AI
streamlit run app.py
```

### Optional CLI & Tests

```bash
# Run full unit test suite
pytest -v

# Run offline mock evaluation (no API key required)
python -m evaluation.test_runner --mode mock

# Run live integration evaluation (requires GEMINI_API_KEY)
python -m evaluation.test_runner --mode integration

# Run standalone AgentPilot AI CLI task
python agent.py "Compare the populations of India and China and compute the difference"
```

---

## Environment Variables & Streamlit Cloud Secrets

Never hardcode or commit API keys to GitHub.

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `GEMINI_API_KEY` | Yes | — | Google Gemini API key for Agent, Vision, Voice STT, and Content Pipeline |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Base Gemini model |
| `GEMINI_VISION_MODEL` | No | `GEMINI_MODEL` | Override model for Vision Studio |
| `GEMINI_AUDIO_MODEL` | No | `GEMINI_MODEL` | Override model for Voice Studio STT |
| `GEMINI_CONTENT_MODEL` | No | `GEMINI_MODEL` | Override model for Content Pipeline |
| `GEMINI_TEMPERATURE` | No | `0.1` | Agent temperature (`0.0–2.0`) |
| `AGENT_MAX_ITERATIONS` | No | `12` | Loop safety limit for LangGraph agent |
| `SEARCH_PROVIDER` | No | `duckduckgo` | `duckduckgo` or `tavily` |
| `TAVILY_API_KEY` | No | — | Optional Tavily API key |

---

## Deploying to Streamlit Community Cloud

1. Push this repository (without `.env` or `.streamlit/secrets.toml`) to a **new GitHub repository**.
2. Visit [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your GitHub repository, branch (`main`), and main file path: **`app.py`**.
4. Open **Advanced settings → Secrets** and add:

   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   SEARCH_PROVIDER = "duckduckgo"
   ```

5. Click **Deploy** and verify the live public URL (test Overview, AI Chat, Vision Studio, Voice Studio, Content Pipeline, Evaluation Center, and Execution History).

> **Note:** Microphone recording (`st.audio_input`) works automatically over HTTPS on Streamlit Community Cloud. Audio transcription uses Gemini multimodal input and Text-to-Speech uses pure-Python `gTTS` — requiring **no `ffmpeg`, `PortAudio`, or local OS audio libraries**.

---

## Screenshots

Add screenshots captured from your deployed app under `screenshots/`:
- `screenshots/overview.png` — Aurora Creative Studio Overview Dashboard
- `screenshots/vision_studio.png` — Vision Studio Lightbox & Follow-Up Q&A
- `screenshots/voice_studio.png` — Voice Studio Dynamic Waveform & Agent Bridge
- `screenshots/content_pipeline.png` — 6-Stage Animated Content Pipeline
- `screenshots/evaluation_center.png` — Evaluation Center & Real Telemetry

---

## Example Use Cases

- **Data Analyst:** Upload a machine learning chart in Vision Studio and ask *"Explain this chart in simple English and highlight anomalies."*
- **Hands-Free Research:** Record a voice prompt asking for a population comparison, edit the transcript if needed, run the live web-search + calculator agent, and listen to the spoken reply.
- **Content Creator:** Enter a topic in the Content Pipeline to run live web research, outline, draft, editorial review, copy polish, and publish a LinkedIn post or blog article ready to download as `.md` or `.txt`.
- **AI Engineer:** Inspect every execution across studios in Execution History and track Tool-Use Eval, Response Quality, and Latency in Evaluation Center.

---

## Future Improvements

- Persistent SQLite/cloud database option for cross-session content generation history on ephemeral hosting.
- Multi-language UI localization and additional TTS voice providers (e.g., ElevenLabs / Edge TTS).
- Batch image comparison in Vision Studio and exportable PDF reports from the Content Pipeline.
- Side-by-side historical evaluation regression charts.
