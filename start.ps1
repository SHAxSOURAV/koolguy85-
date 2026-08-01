Write-Host "Starting Reel Circle API Server on http://0.0.0.0:7777 with hot-reload..." -ForegroundColor Green
if (Test-Path ".venv\Scripts\python.exe") {
    & .venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 7777 --reload
} else {
    uv run uvicorn main:app --host 0.0.0.0 --port 7777 --reload
}
