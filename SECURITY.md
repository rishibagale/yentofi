# Security & Privacy Policy

## Reporting a Vulnerability

If you discover a security or privacy vulnerability in Yentofi, please **do not open a public GitHub issue** with exploit details.

Instead:
1. Use GitHub's **Private Vulnerability Reporting** ("Security" tab → "Report a vulnerability") on `rishibagale/yentofi`, if enabled; or
2. Open a minimal issue asking to establish private contact with the maintainer (`@rishibagale`) without posting sensitive payloads or credentials.

We aim to acknowledge reports promptly and release fixes as quickly as possible.

## Privacy & Credential Hygiene

Yentofi is designed to keep personal cognitive profile data local, while relying on Groq for LLM inference:

- **Never commit `.env` or `memory/*.json`** — both are listed in `.gitignore`.
- **Never paste `GROQ_API_KEY` or personal `user_profile.json` data** into bug reports, pull requests, or screenshots.
- **Profile backups**: Atomic writes create `.bak` files inside `memory/`. Remember that `memory/*.bak` files contain your local profile history and are also gitignored.
- **Third-party inference**: Prompt context (including the summarized profile string and active session messages) is sent to the configured Groq API endpoint during sessions.
