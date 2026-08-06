# Quick Setup Script for Windows
# Run this to install dependencies and start the backend server

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Oral Ulcer Tracker - Quick Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ $pythonVersion found" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Install dependencies
Write-Host ""
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
Set-Location backend
pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Dependencies installed successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to install dependencies" -ForegroundColor Red
    exit 1
}

# Check if model exists
Write-Host ""
Write-Host "Checking HF-UNet model..." -ForegroundColor Yellow
if (Test-Path "..\models\HF_UNet.pth") {
    Write-Host "✓ Model found at models\HF_UNet.pth" -ForegroundColor Green
} else {
    Write-Host "⚠ Model not found. Make sure HF_UNet.pth is in the models folder" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To start the backend server, run:" -ForegroundColor Yellow
Write-Host "  cd backend" -ForegroundColor White
Write-Host "  python app.py" -ForegroundColor White
Write-Host ""
Write-Host "To open the frontend:" -ForegroundColor Yellow
Write-Host "  Open frontend\index.html in your browser" -ForegroundColor White
Write-Host "  OR run: cd frontend && python -m http.server 8000" -ForegroundColor White
Write-Host ""
Write-Host "Default credentials for testing:" -ForegroundColor Cyan
Write-Host "  Create a new account on the registration page" -ForegroundColor White
Write-Host ""
