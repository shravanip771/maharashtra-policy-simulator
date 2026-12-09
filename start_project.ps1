<#
.SYNOPSIS
    Starts both the FastAPI Backend and Vite Frontend servers for Maharashtra Policy Simulator.

.DESCRIPTION
    Launches:
    1. Backend: Python FastAPI server on http://127.0.0.1:8000
    2. Frontend: React + Vite dev server on http://localhost:5173
    Each runs in its own separate PowerShell window so both remain active.
#>

$ErrorActionPreference = "Stop"

# 1. Resolve Project Root
$ProjectRoot = $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $ProjectRoot = (Get-Location).Path
}

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Maharashtra Policy Simulator - Local Development Setup" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "Project Root: $ProjectRoot" -ForegroundColor Gray

# Validate Directory Structure
$FrontendDir = Join-Path $ProjectRoot "frontend"
$BackendDir  = Join-Path $ProjectRoot "backend"

if (-not (Test-Path $BackendDir) -or -not (Test-Path $FrontendDir)) {
    Write-Error "Invalid project structure: 'backend' or 'frontend' directory not found in '$ProjectRoot'."
    exit 1
}

# 2. Locate Python Executable (prioritize local .venv if present)
$VenvCandidate = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$PythonCandidate = "C:\Users\DELL\AppData\Local\Programs\Python\Python312\python.exe"

if (Test-Path $VenvCandidate) {
    $PythonExe = $VenvCandidate
} elseif (Test-Path $PythonCandidate) {
    $PythonExe = $PythonCandidate
} else {
    $PythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($PythonCmd) {
        $PythonExe = $PythonCmd.Source
    } else {
        Write-Error "Python executable not found. Please verify Python 3.12 installation."
        exit 1
    }
}
Write-Host "Python Executable: $PythonExe" -ForegroundColor Gray

# Preflight Check: Verify Required Python Dependencies
$MissingPkgs = & "$PythonExe" -c "
import sys
missing = []
for pkg in ['fastapi', 'uvicorn', 'pydantic', 'sqlalchemy', 'argon2', 'httpx']:
    try:
        __import__(pkg)
    except ImportError:
        missing.append(pkg)
if missing:
    print(', '.join(missing))
    sys.exit(1)
sys.exit(0)
"

if ($LASTEXITCODE -ne 0) {
    Write-Host "========================================================" -ForegroundColor Red
    Write-Host " ERROR: Missing Python dependencies for Backend!" -ForegroundColor Red
    Write-Host " Missing packages: $MissingPkgs" -ForegroundColor Yellow
    Write-Host " Please install required dependencies before starting:" -ForegroundColor Yellow
    Write-Host "   python -m pip install -r requirements.txt" -ForegroundColor White
    Write-Host "========================================================" -ForegroundColor Red
    exit 1
}

# 3. Locate NPM / Node Executable
$NvmDir = "C:\Users\DELL\AppData\Local\nvm\v20.18.0"
$NpmCandidate = Join-Path $NvmDir "npm.cmd"

if (Test-Path $NpmCandidate) {
    $NpmExe = $NpmCandidate
} else {
    $NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $NpmCmd) {
        $NpmCmd = Get-Command npm -ErrorAction SilentlyContinue
    }
    if ($NpmCmd) {
        $NpmExe = $NpmCmd.Source
    } else {
        Write-Error "npm executable not found. Please verify Node/NVM installation."
        exit 1
    }
}
Write-Host "NPM Executable:    $NpmExe" -ForegroundColor Gray
Write-Host "--------------------------------------------------------" -ForegroundColor Cyan

# 4. Launch Backend in a Separate PowerShell Window
Write-Host "[1/2] Launching Backend (FastAPI on http://127.0.0.1:8000)..." -ForegroundColor Yellow

$BackendCmd = @"
`$Host.UI.RawUI.WindowTitle = 'Maharashtra Policy Simulator - Backend (FastAPI :8000)'
Set-Location '$ProjectRoot'
`$env:PYTHONPATH = '$ProjectRoot'
Write-Host '========================================================' -ForegroundColor Green
Write-Host ' Maharashtra Policy Simulator - Backend API Server' -ForegroundColor Green
Write-Host ' Running at: http://127.0.0.1:8000' -ForegroundColor Green
Write-Host ' API Docs:   http://127.0.0.1:8000/docs' -ForegroundColor Green
Write-Host ' Press Ctrl+C to stop the backend server.' -ForegroundColor Yellow
Write-Host '========================================================' -ForegroundColor Green
& '$PythonExe' -m uvicorn backend.main:app --reload --port 8000
"@

Start-Process powershell.exe -ArgumentList "-NoExit", "-Command", $BackendCmd

# 5. Launch Frontend in a Separate PowerShell Window
Write-Host "[2/2] Launching Frontend (Vite on http://localhost:5173)..." -ForegroundColor Yellow

$FrontendCmd = @"
`$Host.UI.RawUI.WindowTitle = 'Maharashtra Policy Simulator - Frontend (Vite :5173)'
Set-Location '$FrontendDir'
if (Test-Path '$NvmDir') {
    `$env:PATH = '$NvmDir;' + `$env:PATH
}
Write-Host '========================================================' -ForegroundColor Green
Write-Host ' Maharashtra Policy Simulator - Frontend UI (Vite)' -ForegroundColor Green
Write-Host ' Running at: http://localhost:5173' -ForegroundColor Green
Write-Host ' Press Ctrl+C to stop the frontend server.' -ForegroundColor Yellow
Write-Host '========================================================' -ForegroundColor Green
& '$NpmExe' run dev
"@

Start-Process powershell.exe -ArgumentList "-NoExit", "-Command", $FrontendCmd

Write-Host "--------------------------------------------------------" -ForegroundColor Cyan
Write-Host "All servers launched successfully in separate windows!" -ForegroundColor Green
Write-Host ""
Write-Host "  Frontend URL: http://localhost:5173" -ForegroundColor White
Write-Host "  Backend API:  http://127.0.0.1:8000" -ForegroundColor White
Write-Host "  Swagger Docs: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "To stop the servers at any time:" -ForegroundColor Yellow
Write-Host "  - Close the respective PowerShell windows, or" -ForegroundColor Yellow
Write-Host "  - Press Ctrl+C in each server window." -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan
