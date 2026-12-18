@echo off
set MODE=%1
if "%MODE%"=="" set MODE=user

if /I "%MODE%"=="admin" (
    set PORT=7778
    set SERVER_MODE=admin
) else if /I "%MODE%"=="all" (
    set PORT=7776
    set SERVER_MODE=all
) else (
    set MODE=user
    set PORT=7777
    set SERVER_MODE=user
)

echo Starting Marine Social Navigation API Server [%MODE% mode] on http://0.0.0.0:%PORT%/docs with hot-reload...
if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port %PORT% --reload
) else (
    uv run uvicorn main:app --host 0.0.0.0 --port %PORT% --reload
)
