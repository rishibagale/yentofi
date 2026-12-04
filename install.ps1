# Yentofi Installer for Windows (PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "--- Yentofi Installer ---" -ForegroundColor Cyan

# Check if Python is installed
if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Python 3.10+ is not installed or not on PATH. Install it from https://python.org" -ForegroundColor Red
    exit 1
}

# Verify Python >= 3.10
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Python 3.10 or higher is required." -ForegroundColor Red
    exit 1
}

# Create virtual environment if missing
if (!(Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating virtual environment in .venv..." -ForegroundColor Yellow
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to create virtual environment." -ForegroundColor Red
        exit 1
    }
}

$VenvPython = ".\.venv\Scripts\python.exe"

Write-Host "Upgrading pip and installing dependencies into .venv..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { exit 1 }

& $VenvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Dependency installation failed." -ForegroundColor Red
    exit 1
}

# Create .env if it doesn't exist
if (!(Test-Path ".env")) {
    Write-Host "Creating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "Remember to add your GROQ_API_KEY in .env before running." -ForegroundColor Yellow
}

Write-Host "`nSetup complete!" -ForegroundColor Green
Write-Host "Start Web UI:   .\run.bat" -ForegroundColor Cyan
Write-Host "Start CLI:      .\.venv\Scripts\python.exe main.py" -ForegroundColor Cyan
Write-Host "Start Voice:    .\.venv\Scripts\python.exe main.py --voice" -ForegroundColor Cyan
