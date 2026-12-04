# Contributing to Yentofi

Thank you for helping make Yentofi more capable, reliable, and impactful! This guide covers where help is most valuable, how to set up a clean development environment, and what we check before merging pull requests.

---

## Priority Contribution Areas

1. **RAG Knowledge Pipeline (`knowledge/retriever.py`)**
   Implement a lightweight local retriever (e.g., curated neuroscience, psychology, learning science, and STEM references) adhering to the `KnowledgeRetriever.retrieve()` contract.
2. **Smarter Profile Intelligence (`memory/profile.py`)**
   Improve cross-session concept synthesis, goal tracking, and gap prioritization while preserving deterministic, schema-safe merging.
3. **Web UI Session History & Progress Charts (`app.py`)**
   Add session transcript export buttons, historical session browsing, and mastery visualizations.
4. **Offline / Multi-Provider LLM Support (`core/agent.py`)**
   Add a clean provider abstraction (for example, Ollama for full offline local inference) alongside Groq.
5. **Streaming & Voice UX (`core/agent.py`, `voice/listener.py`)**
   Add optional token streaming and voice activity detection (VAD) instead of fixed-duration recording.

---

## Development Setup

### 1. Fork and Clone

```bash
git clone https://github.com/<your-username>/yentofi.git
cd yentofi
```

### 2. Create a Virtual Environment & Install Dev Tools

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
cp .env.example .env
```

> **Note:** All unit tests run completely offline without needing a real `GROQ_API_KEY`. Only manual end-to-end runs require a valid key in `.env`.

---

## Running Tests & Quality Checks

Run these checks locally before opening a pull request:

```bash
# 1. Bytecode compilation sanity check
python -m compileall -q core memory voice knowledge tests app.py main.py

# 2. Lint & import/style checks
ruff check .

# 3. Full offline test suite
pytest -v
```

CI runs these exact checks on every push and pull request across Python 3.10, 3.11, and 3.12 (see [ci.yml](.github/workflows/ci.yml)).

---

## Architecture Orientation

Before making larger changes, read [docs/architecture.md](docs/architecture.md). Keep responsibilities cleanly separated:

| Package / File | Responsibility |
| :--- | :--- |
| `core/config.py` | Environment parsing, constants, `AgentConfig`, and API key validation |
| `core/session.py` | Per-session conversation state, bounded windowing, Markdown/transcript formatting |
| `core/prompts.py` | Prompt templates and formatting helpers |
| `core/agent.py` | Groq client orchestration, retries, JSON extraction, and session lifecycle |
| `memory/store.py` | Crash-safe atomic UTF-8 JSON reads/writes and `.bak` recovery |
| `memory/profile.py` | Profile schema normalization and cross-session merge semantics |
| `voice/listener.py` | Microphone capture and local `faster-whisper` transcription |
| `knowledge/retriever.py` | RAG interface stub for grounded domain context |
| `app.py` / `main.py` | Thin Streamlit UI and CLI presentation layers |

---

## Coding & Testing Guidelines

- **Python 3.10+**: Use modern type annotations (`from __future__ import annotations`, `str | None`, `list[str]`).
- **Keep core pure**: Avoid `print()` or Streamlit calls inside `core/`, `memory/`, `voice/`, or `knowledge/`; return structured results or raise domain exceptions (`YentofiError`, `VoiceInputError`).
- **Safe persistence**: Any file persistence must use UTF-8 encoding and atomic replacement (`memory/store.py`).
- **Mock external services in tests**: Never make live Groq network calls, touch microphone hardware, or read/write the user's real `.env` or `memory/user_profile.json` in `tests/`. Always use `tmp_path` and fake clients.
- **Privacy & security**: Never commit `.env`, API keys, or personal `memory/*.json` files.

---

## Pull Request Workflow

1. Create a focused branch from `main`:
   ```bash
   git checkout -b feat/short-descriptive-name
   ```
2. Keep commits clean and descriptive (e.g., `fix(memory): preserve insertion order when merging interests`).
3. Add or update unit tests covering your changes and bug fixes.
4. Update `README.md` or `docs/architecture.md` if behavior, configuration, or project layout changed.
5. Open a PR using the repository PR template and ensure CI passes.

---

## Questions?

Open a GitHub issue (without sharing API keys or personal profile JSON) or reach out via [github.com/rishibagale/yentofi](https://github.com/rishibagale/yentofi).
