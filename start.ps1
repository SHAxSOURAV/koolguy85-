param (
    [string]$Mode = "user"
)

if ($Mode -eq "admin") {
    $Port = 7778
    $env:SERVER_MODE = "admin"
} elseif ($Mode -eq "all") {
    $Port = 7776
    $env:SERVER_MODE = "all"
} else {
    $Mode = "user"
    $Port = 7777
    $env:SERVER_MODE = "user"
}

Write-Host "Starting Marine Social Navigation API Server [$Mode mode] on http://0.0.0.0:$Port/docs with hot-reload..." -ForegroundColor Green

if (Test-Path ".venv\Scripts\python.exe") {
    & .venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port $Port --reload
} else {
    uv run uvicorn main:app --host 0.0.0.0 --port $Port --reload
}
