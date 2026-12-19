Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvScripts = Join-Path $Root ".venv\Scripts"
$PythonExe = Join-Path $VenvScripts "python.exe"

if (-not (Test-Path $PythonExe)) {
    throw "Missing Python environment at $PythonExe. Run: python -m venv .venv"
}

if (-not (Test-Path (Join-Path $FrontendDir "package.json"))) {
    throw "Missing frontend package.json at $FrontendDir"
}

$VenvFfmpeg = Join-Path $VenvScripts "ffmpeg.exe"
if (-not (Test-Path $VenvFfmpeg)) {
    $BundledFfmpeg = & $PythonExe -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
    if (-not $BundledFfmpeg -or -not (Test-Path $BundledFfmpeg)) {
        throw "Missing bundled FFmpeg. Reinstall backend requirements."
    }
    Copy-Item -LiteralPath $BundledFfmpeg -Destination $VenvFfmpeg
}
$env:Path = "$VenvScripts;$env:Path"

$frontendNodeModules = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $frontendNodeModules)) {
    Write-Host "Installing frontend dependencies..."
    Push-Location $FrontendDir
    try {
        npm install
    } finally {
        Pop-Location
    }
}

function Start-TerminalWindow {
    param(
        [string]$Title,
        [string]$WorkingDir,
        [string]$Command
    )

    Start-Process powershell.exe -ArgumentList @(
        '-NoExit',
        '-Command',
        "Set-Location '$WorkingDir'; $Command"
    ) | Out-Null

    Write-Host "Started $Title"
}

Write-Host "Starting FusionRAG locally..."

Start-TerminalWindow -Title "FusionRAG Backend" -WorkingDir $BackendDir -Command "& '$PythonExe' -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"
Start-TerminalWindow -Title "FusionRAG Celery Worker" -WorkingDir $BackendDir -Command "& '$PythonExe' -m celery -A tasks.celery_app worker --loglevel=info --pool=solo --concurrency=1"
Start-TerminalWindow -Title "FusionRAG Frontend" -WorkingDir $FrontendDir -Command "npm run dev -- --host 0.0.0.0"

Write-Host ""
Write-Host "Local services are starting in separate terminal windows."
Write-Host "Frontend: http://localhost:5173"
Write-Host "Backend:  http://localhost:8000"
Write-Host "API docs: http://localhost:8000/docs"
Write-Host ""
Write-Host "Prerequisites: Redis, Qdrant, and FFmpeg must already be running locally."
