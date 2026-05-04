# AI Intel Brief Bot - Windows Launch Script
# Usage: .\run.ps1

param(
    [string]$input = '{"idea":"ok"}'
)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = $scriptDir

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " AI Intel Brief Bot - Local Run" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Check .env file
$envFile = Join-Path $projectDir ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "[WARN] .env not found, copying from .env.example ..." -ForegroundColor Yellow
    $exampleFile = Join-Path $projectDir ".env.example"
    if (Test-Path $exampleFile) {
        Copy-Item $exampleFile $envFile
        Write-Host "[INFO] .env created, please edit it and run again" -ForegroundColor Yellow
        Write-Host "       File: $envFile" -ForegroundColor Yellow
    }
    exit 1
}

# Find Python
$venvPython = Join-Path $projectDir ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    $python = $venvPython
    Write-Host "[ENV] Using .venv Python" -ForegroundColor Green
} else {
    $python = "python"
    Write-Host "[ENV] Using system Python" -ForegroundColor Green
}

# Check dependencies
Write-Host "[CHECK] Verifying dependencies..." -ForegroundColor Gray
$depsOk = & $python -c "import requests,pydantic,langgraph,jinja2,langchain; print('OK')" 2>&1
if (-not ($depsOk -match "OK")) {
    Write-Host "[ERROR] Missing dependencies" -ForegroundColor Red
    Write-Host "        Run: pip install langchain langchain-openai langgraph langgraph-checkpoint langgraph-prebuilt langgraph-sdk langsmith pydantic Jinja2 python-dotenv requests duckduckgo-search" -ForegroundColor Red
    exit 1
}

# Switch to project directory
Set-Location $projectDir

Write-Host "[RUN] Starting workflow..." -ForegroundColor Green
$runLocalPy = Join-Path $projectDir "run_local.py"
& $python $runLocalPy
