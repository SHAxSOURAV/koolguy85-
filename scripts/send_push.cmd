@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"

if exist "%PROJECT_ROOT%\.venv\Scripts\python.exe" (
    "%PROJECT_ROOT%\.venv\Scripts\python.exe" "%SCRIPT_DIR%send_push_notification.py" %*
) else (
    python "%SCRIPT_DIR%send_push_notification.py" %*
)
endlocal
