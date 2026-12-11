@echo off
setlocal EnableExtensions
title Palm Reading App

REM ============================================================
REM  One-click launcher. Works from any folder and any PC.
REM  - Finds its own folder (no hard-coded paths)
REM  - Picks a supported Python (3.10 - 3.12) automatically
REM  - Creates .venv and installs requirements on first run
REM  - Starts the Streamlit app
REM ============================================================

cd /d "%~dp0"
if errorlevel 1 (
    echo [ERROR] Could not open the project folder: "%~dp0"
    goto :fail
)

if not exist "app.py" (
    echo [ERROR] app.py was not found in "%CD%".
    echo         Keep Run.bat in the same folder as app.py.
    goto :fail
)
if not exist "requirements.txt" (
    echo [ERROR] requirements.txt was not found in "%CD%".
    goto :fail
)

set "VENV_DIR=%CD%\.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "STAMP_FILE=%VENV_DIR%\.requirements_stamp"

REM ---- 1. Reuse a working virtual environment, otherwise rebuild it ----
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import sys" >nul 2>&1
    if errorlevel 1 (
        echo [INFO] The existing .venv does not work on this PC ^(copied from another machine?^). Rebuilding it...
        rmdir /s /q "%VENV_DIR%"
        if exist "%VENV_DIR%" (
            echo [ERROR] Could not delete the old .venv folder. Close other programs using it and delete it by hand.
            goto :fail
        )
    )
)

if exist "%VENV_PY%" goto :have_venv

REM ---- 2. Find a supported Python: 3.12, 3.11, 3.10 (3.13/3.14 are not supported by MediaPipe yet) ----
set "PYCMD="
where py >nul 2>&1
if not errorlevel 1 (
    for %%V in (3.12 3.11 3.10) do (
        if not defined PYCMD (
            py -%%V -c "import sys" >nul 2>&1
            if not errorlevel 1 set "PYCMD=py -%%V"
        )
    )
)
if not defined PYCMD (
    where python >nul 2>&1
    if not errorlevel 1 (
        python -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,12) else 1)" >nul 2>&1
        if not errorlevel 1 set "PYCMD=python"
    )
)
if not defined PYCMD (
    echo [ERROR] No supported Python found. This project needs Python 3.10, 3.11 or 3.12.
    echo         Python 3.13 / 3.14 will NOT work ^(MediaPipe has no builds for them yet^).
    echo         Install Python 3.12 from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^),
    echo         then double-click Run.bat again.
    goto :fail
)

echo [INFO] Using: %PYCMD%
%PYCMD% --version
echo [INFO] Creating virtual environment ^(first run only^)...
%PYCMD% -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [ERROR] Could not create the virtual environment.
    goto :fail
)
if not exist "%VENV_PY%" (
    echo [ERROR] The virtual environment was created but python.exe is missing.
    goto :fail
)

:have_venv

REM ---- 3. Install requirements (first run, or when requirements.txt changed) ----
for %%F in ("requirements.txt") do set "REQ_STAMP=%%~tF %%~zF"
set "OLD_STAMP="
if exist "%STAMP_FILE%" set /p OLD_STAMP=<"%STAMP_FILE%"

if "%OLD_STAMP%"=="%REQ_STAMP%" goto :deps_ok

echo [INFO] Installing requirements. This can take several minutes the first time, and needs internet...
"%VENV_PY%" -m pip install --upgrade pip >nul 2>&1
"%VENV_PY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Installing the requirements failed.
    echo         - Check your internet connection and try again.
    echo         - If it keeps failing, delete the .venv folder and run again.
    echo         - Make sure you are not using Python 3.13 or 3.14.
    goto :fail
)
>"%STAMP_FILE%" echo %REQ_STAMP%

:deps_ok

REM ---- 4. Check the model file ----
if not exist "models\hand_landmarker.task" (
    echo [WARNING] models\hand_landmarker.task is missing. The app will try to download it,
    echo           or use the less reliable backup detector.
)

REM ---- 5. Optional AI key notice ----
if not exist ".env" (
    echo [INFO] No .env file found, so the app starts in OFFLINE mode ^(no Gemini key needed^).
    echo        To use AI, copy .env.example to .env and add your own key.
)

REM ---- 6. Start the app ----
set "STREAMLIT_BROWSER_GATHER_USAGE_STATS=false"
echo.
echo [INFO] Starting the app... your browser will open automatically.
echo        If it does not, open the "Local URL" shown below. Press Ctrl+C in this window to stop.
echo.
"%VENV_PY%" -m streamlit run app.py
if errorlevel 1 (
    echo.
    echo [ERROR] The app stopped with an error ^(see the messages above^).
    echo         If a package is missing, delete the .venv folder and run Run.bat again.
    echo         If the port is busy, close other Streamlit windows and try again.
    goto :fail
)

endlocal
exit /b 0

:fail
echo.
echo ------------------------------------------------------------
echo  The launcher stopped. Read the message above, then press any
echo  key to close this window.
echo ------------------------------------------------------------
pause >nul
endlocal
exit /b 1
