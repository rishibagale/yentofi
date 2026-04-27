# Yentofi One-Line Installer for Windows
Write-Host "--- Yentofi Installer ---" -ForegroundColor Cyan

# Check if Python is installed
if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Python is not installed. Please install it from python.org" -ForegroundColor Red
    exit
}

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

# Create .env if it doesn't exist
if (!(Test-Path .env)) {
    Write-Host "Creating .env file..." -ForegroundColor Yellow
    Copy-Item .env.example .env
}

Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "To start the Mobile-Friendly UI, run:" -ForegroundColor Cyan
Write-Host "streamlit run app.py" -ForegroundColor White
