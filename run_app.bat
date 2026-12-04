@echo off

if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe iniciar.py
) else (
    python iniciar.py
)
echo.
pause