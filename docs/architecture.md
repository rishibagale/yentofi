# Yentofi Architecture

## Overview

Yentofi is a single-machine Python application that orchestrates Socratic learning sessions between a user, the Groq LLM API, and an atomic local profile store.

## Core Loop

```text
Session Start
    -> Load and normalize user profile from disk (memory/store.py -> memory/profile.py)
    -> Generate focused challenge goal (LLM call, with graceful fallback on non-auth errors)
    -> Format SYSTEM_PROMPT with profile summary + session goal

Per Turn
    -> Receive user input (CLI text, local Whisper voice, or Streamlit Web UI)
    -> Build request using bounded windowed history (core/session.py)
    -> Call Groq chat completions synchronously with transient retry/backoff
    -> Commit (user, assistant) pair atomically ONLY after a valid response returns

Session End (Idempotent)
    -> Skip if already ended or fewer than 2 messages exist
    -> Extract structured JSON insights at low temperature (0.2) + JSON mode
    -> Parse JSON robustly (handling code fences or surrounding prose)
    -> Merge deterministically into UserProfile and save atomically with .bak backup
```

## Components

### `core/config.py`
Centralizes `AgentConfig`, environment variable parsing (`GROQ_API_KEY`, `YENTOFI_MODEL`, `YENTOFI_PROFILE_PATH`, `YENTOFI_MAX_HISTORY_MESSAGES`, `YENTOFI_REQUEST_TIMEOUT`), and `is_valid_api_key()` validation (rejecting blank values and the `.env.example` placeholder).

### `core/session.py`
Encapsulates per-session state (`Session`): `session_id`, `started_at`, `goal`, `history`, and `ended` idempotency guard. Provides `commit_turn()`, aligned `windowed_history()`, `format_transcript()`, and `to_markdown()`.

### `core/prompts.py`
Holds `SYSTEM_PROMPT`, `SESSION_GOAL_PROMPT`, `PROFILE_EXTRACTION_PROMPT`, and formatting helpers (`format_system_prompt`, `format_goal_prompt`, `format_extraction_prompt`).

### `core/agent.py`
Implements `YentofiAgent` and domain exceptions (`YentofiError`, `ConfigurationError`, `LLMError`). Handles Groq API calls with retry/backoff for transient errors (`RateLimitError`, `APIConnectionError`, `APITimeoutError`, `InternalServerError`), immediate failure on authentication errors, and `extract_json_object()` for resilient JSON parsing.

### `memory/store.py`
Provides low-level UTF-8 JSON persistence:
- `save_json_atomic()`: Safely handles bare relative filenames, writes to a same-directory temp file, flushes with `os.fsync()`, refreshes `<name>.bak`, and swaps via `os.replace()`.
- `load_json_safe()`: Preserves unreadable files as `.corrupt.<timestamp>.bak` and recovers from `<name>.bak` or clean defaults.

### `memory/profile.py`
Manages `UserProfile` normalization and merging:
- Uses deep-copied defaults so instances never share mutable state.
- Merges list fields (`interests`, `thinking_patterns`, `current_goals`, `knowledge_gaps`) in insertion order with case-insensitive deduplication and bounded retention (`MAX_LIST_ITEMS = 25`).
- Applies optional `resolved_gaps` removal.
- Normalizes `knowledge_domains` case-insensitively with monotonic progression (`beginner` < `intermediate` < `advanced`).
- Protects `session_count` and `last_updated` from LLM overwrites.

### `voice/listener.py`
Wraps `sounddevice`, `soundfile`, and `faster-whisper` for CPU-based speech-to-text. Maps dependency, device, and transcription errors to `VoiceInputError` and guarantees temporary WAV file cleanup in `finally` blocks.

### `knowledge/retriever.py`
Defines the documented `KnowledgeChunk` and `KnowledgeRetriever` stub interface for the planned RAG pipeline.

### Entrypoints (`main.py` and `app.py`)
- `main.py` runs CLI text and voice modes, `--show-profile`, `--model`, and `--profile` flags, handling per-turn errors without aborting the session.
- `app.py` runs the Streamlit Web UI, loads `.env`, validates keys, exposes model selection, session goal, sidebar profile inspection, and explicit **End & Save** / **Reset Chat** actions.

## Data Flow

```text
memory/user_profile.json (local disk)
        |
        v
UserProfile.to_string()
        |
        v
SYSTEM_PROMPT + Session.windowed_history()
        |
        v
Groq API (Chat Completions with retries)
        |
        v
Response -> User (CLI / Streamlit)
        |
        v (on session end)
PROFILE_EXTRACTION_PROMPT -> Groq API -> extract_json_object()
        |
        v
UserProfile.update() -> save_json_atomic() -> memory/user_profile.json
```

## Privacy Model

- **User profile**: Local disk only (`memory/user_profile.json`, gitignored).
- **Credentials**: Stored locally in `.env` (gitignored); never logged or committed.
- **Inference**: Conversation turns and profile context are sent to Groq's API for inference (subject to Groq's privacy policy).
- **Telemetry**: Zero analytics, tracking, or third-party data collection by Yentofi.
