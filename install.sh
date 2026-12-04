#!/usr/bin/env bash
set -euo pipefail

echo "--- Yentofi Installer ---"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: Python 3.10+ is not installed. Please install Python 3 first."
    exit 1
fi

if ! python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"; then
    echo "Error: Python 3.10 or higher is required."
    exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "Creating virtual environment in .venv..."
    python3 -m venv .venv
fi

echo "Upgrading pip and installing dependencies into .venv..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

if [ ! -f ".env" ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "Remember to add your GROQ_API_KEY in .env before running."
fi

echo ""
echo "Setup complete!"
echo "Start Web UI:   .venv/bin/python -m streamlit run app.py"
echo "Start CLI:      .venv/bin/python main.py"
echo "Start Voice:    .venv/bin/python main.py --voice"
