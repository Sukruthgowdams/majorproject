# Smart Classroom Management System - Windows Startup Script
# This script starts both the backend and frontend services

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "[INFO] Smart Classroom Management System" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Python is not installed. Please install Python 3.8 or higher." -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists
if (-not (Test-Path "venv")) {
    Write-Host "[INFO] Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "[INFO] Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Install dependencies if needed
if (-not (Test-Path "venv\.installed")) {
    Write-Host "[INFO] Installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    New-Item -Path "venv\.installed" -ItemType File -Force | Out-Null
}

# Check if .env file exists
if (-not (Test-Path ".env")) {
    Write-Host "[WARN] No .env file found. Copying from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "[WARN] Please edit .env file with your API keys before continuing." -ForegroundColor Yellow
    Write-Host "Press Enter to continue or Ctrl+C to exit..."
    Read-Host
}

# Create demo data if not exists
if (-not (Test-Path "data\course_materials") -or ((Get-ChildItem "data\course_materials" -ErrorAction SilentlyContinue).Count -eq 0)) {
    Write-Host "[INFO] Generating demo data..." -ForegroundColor Yellow
    python scripts\demo_data.py
}

# Check if FAISS index exists
if (-not (Test-Path "embeddings\faiss_index")) {
    Write-Host "[INFO] FAISS index not found. Running ingestion..." -ForegroundColor Yellow
    python backend\rag\ingest.py --source data\course_materials
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "[INFO] Starting Services..." -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Set PYTHONPATH to project root so modules can be resolved
$env:PYTHONPATH = $(Get-Location).Path
$env:PYTHONIOENCODING = "utf-8"

# Start backend in background
Write-Host "[INFO] Starting Backend (FastAPI)..." -ForegroundColor Green
$backend = Start-Process python -ArgumentList "-m", "backend.main" -PassThru -NoNewWindow

# Wait for backend to start
Write-Host "[INFO] Waiting for backend to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Start frontend
Write-Host "[INFO] Starting Frontend (Streamlit)..." -ForegroundColor Green
$frontend = Start-Process python -ArgumentList "-m", "streamlit", "run", "frontend\streamlit_app.py" -PassThru -NoNewWindow

Write-Host ""
Write-Host "=========================================" -ForegroundColor Green
Write-Host "[SUCCESS] Services Started!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host ""
Write-Host "[URL] Backend API: http://localhost:8000" -ForegroundColor Cyan
Write-Host "[URL] API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "[URL] Frontend: http://localhost:8501" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Yellow
Write-Host ""

# Wait for user interrupt
try {
    while ($true) {
        Start-Sleep -Seconds 1
    }
}
finally {
    Write-Host ""
    Write-Host "[INFO] Stopping services..." -ForegroundColor Yellow
    Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $frontend.Id -Force -ErrorAction SilentlyContinue
}
