# Start E-Learning Platform Server
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "  Starting E-Learning Platform..." -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "[INFO] Activating virtual environment (.venv)..." -ForegroundColor Yellow
    .venv\Scripts\Activate.ps1
} elseif (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "[INFO] Activating virtual environment (venv)..." -ForegroundColor Yellow
    venv\Scripts\Activate.ps1
}

Write-Host "[INFO] Running main.py..." -ForegroundColor Yellow
python main.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "[ERROR] The server stopped or failed to start with code $LASTEXITCODE." -ForegroundColor Red
    Read-Host "Press Enter to exit"
}
