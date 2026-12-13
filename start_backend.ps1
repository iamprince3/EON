# Launch EON FastAPI Backend on localhost:8000 (Portable)
$RootDir = $PSScriptRoot
Set-Location (Join-Path $RootDir "backend")
& (Join-Path $RootDir ".venv\Scripts\python.exe") -m uvicorn eon_api.app:app --host 127.0.0.1 --port 8000
