# Yentofi Architecture

## Overview

Yentofi is a single-machine Python application that orchestrates a session loop between the user, an LLM, and a local user profile store.

## Core Loop

```
Session Start
    → Load user profile from disk
    → Generate session goal (LLM call)
    → Format system prompt with profile + goal

Per Turn
    → Receive user input (text or voice)
    → Append to conversation history
    → Call LLM with full history + system prompt
    → Stream response to user

Session End
    → Send full conversation to LLM for profile extraction
    → Parse extracted JSON
    → Merge with existing profile
    → Save to disk
```

## Components

### core/agent.py
Orchestrates everything. Holds conversation history in memory per session. Makes all LLM API calls via Groq SDK.

### core/prompts.py
All prompts live here. Three prompts:
- `SYSTEM_PROMPT` — defines Yentofi's behavior and injects user profile
- `PROFILE_EXTRACTION_PROMPT` — extracts structured profile data from conversation
- `SESSION_GOAL_PROMPT` — generates a focused goal for each session

### memory/profile.py
Manages the user profile JSON file. Handles loading, merging updates, and saving. Profile lives at `memory/user_profile.json` which is gitignored.

### voice/listener.py
Wraps faster-whisper for CPU-based speech-to-text. Records audio via sounddevice, transcribes locally.

## Data Flow

```
user_profile.json (local disk)
        ↓
UserProfile.to_string()
        ↓
SYSTEM_PROMPT (injected)
        ↓
Groq API (LLM inference)
        ↓
Response → user
        ↓
(end of session)
        ↓
PROFILE_EXTRACTION_PROMPT
        ↓
Groq API → JSON
        ↓
UserProfile.update() → saved to disk
```

## Privacy Model

- User profile: local disk only, gitignored
- Conversation: sent to Groq API for inference (see Groq's privacy policy)
- No telemetry, no logging, no external data collection by Yentofi itself
