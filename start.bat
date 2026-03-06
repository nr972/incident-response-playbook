@echo off
setlocal enabledelayedexpansion

REM Incident Response Playbook — Startup Script (Windows)
REM Starts the FastAPI backend and Streamlit frontend

set API_PORT=8000
set FRONTEND_PORT=8501

REM --- Check Python version ---
set PYTHON=
for %%C in (python3 python) do (
    where %%C >nul 2>&1
    if not errorlevel 1 (
        for /f "tokens=*" %%V in ('%%C -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2^>nul') do set PYVER=%%V
        for /f "tokens=*" %%M in ('%%C -c "import sys; print(sys.version_info.major)" 2^>nul') do set PYMAJOR=%%M
        for /f "tokens=*" %%N in ('%%C -c "import sys; print(sys.version_info.minor)" 2^>nul') do set PYMINOR=%%N
        if !PYMAJOR! GEQ 3 if !PYMINOR! GEQ 11 (
            set PYTHON=%%C
            echo Found Python !PYVER! ^(%%C^)
            goto :found_python
        )
    )
)

echo Error: Python 3.11 or higher is required.
echo Please install Python from https://www.python.org/downloads/
exit /b 1

:found_python

REM --- Create and activate virtual environment ---
cd /d "%~dp0"

if not exist ".venv" (
    echo Creating virtual environment...
    %PYTHON% -m venv .venv
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM --- Install dependencies ---
echo Installing dependencies...
pip install -e . --quiet

REM --- Load .env if present ---
if exist .env (
    echo Loading .env file...
    for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
        set "LINE=%%A"
        if not "!LINE:~0,1!"=="#" (
            if not "%%A"=="" set "%%A=%%B"
        )
    )
)

REM --- Check ports ---
netstat -an | findstr ":%API_PORT% " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo Error: Port %API_PORT% is already in use.
    exit /b 1
)

netstat -an | findstr ":%FRONTEND_PORT% " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo Error: Port %FRONTEND_PORT% is already in use.
    exit /b 1
)

REM --- Start API server ---
echo Starting API server on port %API_PORT%...
start /B python -m uvicorn irp_app.main:app --host 0.0.0.0 --port %API_PORT%

REM --- Start Streamlit frontend ---
echo Starting frontend on port %FRONTEND_PORT%...
start /B python -m streamlit run irp_frontend/app.py --server.port %FRONTEND_PORT% --server.headless true

REM --- Wait briefly, then open browser ---
timeout /t 3 /nobreak >nul

echo.
echo ============================================
echo   Incident Response Playbook is running!
echo   Frontend: http://localhost:%FRONTEND_PORT%
echo   API docs: http://localhost:%API_PORT%/docs
echo   Close this window to stop.
echo ============================================
echo.

start http://localhost:%FRONTEND_PORT%

REM --- Keep window open ---
echo Press any key to stop all services...
pause >nul

echo.
echo Shutting down...
taskkill /F /FI "WINDOWTITLE eq uvicorn*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq streamlit*" >nul 2>&1
REM Also kill by port as fallback
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":%API_PORT% " ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":%FRONTEND_PORT% " ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
echo All services stopped.
