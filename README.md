<div align="center">

![Yentofi Banner](docs/images/banner.png)

# Yentofi

**Adaptive Intelligence Companion**

*Make ordinary people extraordinary.*

[![CI](https://github.com/rishibagale/yentofi/actions/workflows/ci.yml/badge.svg)](https://github.com/rishibagale/yentofi/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![Built with Groq](https://img.shields.io/badge/inference-Groq-orange.svg)](https://groq.com)

[Quick Start](#-quick-start) • [Running Yentofi](#-running-yentofi) • [Configuration](#%EF%B8%8F-configuration) • [Architecture](docs/architecture.md) • [Contributing](CONTRIBUTING.md)

</div>

---

## 💡 What is Yentofi?

Yentofi is an open-source adaptive intelligence companion that grows with you across sessions.

Instead of giving shallow answers like a generic chatbot, Yentofi maintains a local, persistent model of your knowledge, gaps, goals, and thinking patterns — then uses Socratic questioning to stretch your thinking just beyond your current level.

> **The difference:** It is not a lecture bot or a search engine. It is a thinking partner that asks sharp questions before giving answers.

---

## ⚙️ How It Works

```mermaid
flowchart TD
    A["Speak or Type (CLI / Voice / Web UI)"] --> B["Load Local Profile (memory/user_profile.json)"]
    B --> C["Generate Challenge Session Goal"]
    C --> D["Socratic Turn Loop (Bounded Context + Retries)"]
    D --> E["End Session: Extract Structured Insights (JSON)"]
    E --> F["Merge & Save Atomically (Backup-Safe)"]
    F --> G["Next Session Adapts to Your Growth"]
```

*Your profile stays **locally on your machine** in `memory/user_profile.json` (gitignored). Only conversation turns and your prompt-formatted profile summary are sent to the Groq API for inference.*

---

## ✨ Features

- 🧠 **Adaptive Local Profiling** — Tracks interests, knowledge domains, thinking patterns, goals, and knowledge gaps with monotonic mastery progression (`beginner` → `intermediate` → `advanced`) and automatic gap resolution.
- 🗣️ **Socratic Method & ZPD** — Challenges assumptions one question at a time inside your zone of proximal development.
- 🌐 **Mobile-Friendly Web UI** — Responsive Streamlit interface with model selection, live session goal display, sidebar profile viewer, and explicit **End & Save** session persistence.
- 💻 **Interactive CLI & Local Voice Mode** — Text mode (`python main.py`) plus CPU-only speech-to-text via `faster-whisper` (`python main.py --voice`).
- 🛡️ **Built for Reliability** — Validated configuration, transient Groq API retries with exponential backoff, bounded conversation windowing, and atomic UTF-8 JSON persistence with `.bak` corruption recovery.
- 🔒 **Privacy-First & Zero Telemetry** — No analytics, no external databases, and no hidden cloud storage.

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** ([python.org](https://www.python.org/downloads/))
- A free **Groq API Key** from [console.groq.com](https://console.groq.com)
- *(Optional, for `--voice` mode)* A working microphone and PortAudio (bundled on Windows/macOS wheels; `portaudio19-dev` on Debian/Ubuntu)

### Option A: Automated Setup (Recommended)

Both installer scripts create an isolated `.venv` virtual environment, install dependencies, and initialize `.env` from `.env.example`.

**Windows (PowerShell):**
```powershell
git clone https://github.com/rishibagale/yentofi.git
cd yentofi
powershell -ExecutionPolicy Bypass -File install.ps1
```

**macOS / Linux:**
```bash
git clone https://github.com/rishibagale/yentofi.git
cd yentofi
chmod +x install.sh
./install.sh
```

Then open `.env` and replace `your_groq_api_key_here` with your real Groq API key.

### Option B: Manual Setup

```bash
git clone https://github.com/rishibagale/yentofi.git
cd yentofi

python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt

# Copy environment template and set GROQ_API_KEY
cp .env.example .env   # Windows PowerShell: Copy-Item .env.example .env
```

---

## 🖥️ Running Yentofi

| Mode | Windows Command | macOS / Linux Command |
| :--- | :--- | :--- |
| **Web UI (Desktop & Mobile)** | `.\run.bat` *(or `.venv\Scripts\python.exe -m streamlit run app.py`)* | `.venv/bin/python -m streamlit run app.py` |
| **CLI Text Mode** | `.venv\Scripts\python.exe main.py` | `.venv/bin/python main.py` |
| **CLI Voice Mode** | `.venv\Scripts\python.exe main.py --voice` | `.venv/bin/python main.py --voice` |
| **View Local Profile** | `.venv\Scripts\python.exe main.py --show-profile` | `.venv/bin/python main.py --show-profile` |

### CLI Options

```text
python main.py [--voice] [--duration SECONDS] [--model MODEL_ID] [--profile PATH] [--show-profile]
```

- `--voice` — Capture microphone audio per turn and transcribe locally with `faster-whisper`.
- `--duration` — Recording length per turn in seconds (default: `8`).
- `--model` — Override `YENTOFI_MODEL` for this run.
- `--profile` — Load and save a custom profile JSON path (default: `memory/user_profile.json`).
- `--show-profile` — Print your current profile summary without making any API call.

### Access Web UI on Mobile

1. Start the Web UI (`.\run.bat` or `streamlit run app.py`).
2. Ensure your phone and computer are on the same Wi-Fi network.
3. Open the **Network URL** printed by Streamlit (for example, `http://192.168.1.42:8501`) on your phone's browser.
4. If your key is not in `.env`, enter your Groq API key in the sidebar and click **End & Save** when finished to extract and save session insights.

---

## ⚙️ Configuration

All settings can be placed in `.env` or exported as environment variables:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GROQ_API_KEY` | *(required)* | Your Groq API key from `console.groq.com`. Placeholder values are rejected. |
| `YENTOFI_MODEL` | `llama-3.3-70b-versatile` | Groq model identifier used for chat, goals, and profile extraction. |
| `YENTOFI_PROFILE_PATH` | `memory/user_profile.json` | Path to the local JSON file storing your adaptive profile. |
| `YENTOFI_MAX_HISTORY_MESSAGES` | `40` | Maximum recent messages sent per turn to avoid context overflow. |
| `YENTOFI_REQUEST_TIMEOUT` | `30` | Timeout in seconds for each Groq API request. |

---

## 📂 Project Structure

```text
yentofi/
├── core/
│   ├── __init__.py
│   ├── agent.py           # YentofiAgent, retries, JSON extraction, session orchestration
│   ├── config.py          # AgentConfig, env parsing, API key validation
│   ├── prompts.py         # System, session-goal, and profile-extraction prompts
│   └── session.py         # Session state, bounded history windowing, markdown formatting
├── memory/
│   ├── __init__.py
│   ├── profile.py         # UserProfile schema normalization and smart cross-session merge
│   └── store.py           # Atomic UTF-8 JSON writes and .bak corruption recovery
├── voice/
│   ├── __init__.py
│   └── listener.py        # Local faster-whisper voice capture & safe temp file cleanup
├── knowledge/
│   ├── __init__.py
│   └── retriever.py       # Documented RAG stub interface (planned Roadmap feature)
├── tests/                 # Offline pytest suite (mocked Groq/audio, isolated tmp_path)
├── docs/
│   ├── images/banner.png
│   ├── architecture.md    # Technical architecture & data flow
│   └── contributing.md    # Pointer to root CONTRIBUTING.md
├── .github/
│   ├── workflows/ci.yml   # GitHub Actions CI (syntax, Ruff lint, pytest across Python 3.10–3.12)
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
├── app.py                 # Streamlit Web UI
├── main.py                # CLI entrypoint (text & voice)
├── install.ps1            # Windows .venv setup script
├── install.sh             # macOS/Linux .venv setup script
├── run.bat                # Windows Web UI launcher
├── pyproject.toml         # Package metadata, pytest, and Ruff configuration
├── requirements.txt       # Runtime dependencies
├── requirements-dev.txt   # Runtime + test/lint dependencies
├── .env.example           # Environment template
├── CONTRIBUTING.md        # Contributor guide
├── CODE_OF_CONDUCT.md     # Community standards
├── SECURITY.md            # Security & privacy policy
└── LICENSE                # MIT License
```

---

## 🧪 Development & Testing

Install development dependencies inside `.venv`:

```bash
pip install -r requirements-dev.txt
```

Run the full offline test suite and checks:

```bash
python -m compileall -q core memory voice knowledge tests app.py main.py
ruff check .
pytest -v
```

All tests run completely offline using fake Groq/audio doubles and temporary directories (`tmp_path`), so running tests never spends API quota or modifies your `.env` or `memory/user_profile.json`.

---

## 🔧 Troubleshooting

- **`GROQ_API_KEY is missing or still set to the placeholder value`**
  Open `.env` and replace `your_groq_api_key_here` with a real key from [console.groq.com](https://console.groq.com).
- **Command not found / wrong Python environment on Windows**
  Always invoke Yentofi via `.venv\Scripts\python.exe` (or `.\run.bat`), especially if multiple Python installations exist on `PATH`.
- **Voice mode fails with PortAudio / microphone errors**
  Verify a default input microphone is connected and permitted by your OS. On Ubuntu/Debian, install PortAudio headers (`sudo apt-get install libportaudio2`).
- **Phone cannot reach Streamlit Network URL**
  Confirm both devices share the same Wi-Fi (not guest isolation) and allow port `8501` through your local firewall.
- **Corrupted `user_profile.json`**
  Yentofi automatically preserves broken files as `user_profile.corrupt.<timestamp>.json.bak` and restores from `user_profile.json.bak` when available.

---

## 🗺️ Roadmap

- [ ] **RAG Pipeline**: Domain knowledge base in neuroscience, psychology, and STEM via `knowledge/retriever.py`.
- [ ] **Web UI Progress Views**: Session history browser and domain mastery charts.
- [ ] **Local LLM Backend**: Offline inference support via Ollama.
- [ ] **Session Export UI**: One-click Markdown export from the Web UI (core formatting already available in `Session.to_markdown()`).
- [ ] **Multimodal Reasoning**: Image and diagram exploration.

---

## 🤝 Contributing

Contributions are warmly welcomed! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for setup, coding standards, testing expectations, and high-priority contribution areas.

Please also review our [Code of Conduct](CODE_OF_CONDUCT.md) and [Security Policy](SECURITY.md).

---

## 🛠️ Built by

**Rishi Bagale** • [github.com/rishibagale](https://github.com/rishibagale) • Licensed under [MIT](LICENSE)

<div align="center">

*“Make ordinary people extraordinary.”*

# y e n t o f i

</div>
