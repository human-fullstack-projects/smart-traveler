@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0\.."

if not exist ".env" (
    echo [%date% %time%] Missing .env file >> scripts\vector_db_reset.log
    exit /b 1
)

if exist "scripts\reset_vector_db.lock" (
    echo [%date% %time%] Skipped: previous run still in progress >> scripts\vector_db_reset.log
    exit /b 1
)
echo locked > "scripts\reset_vector_db.lock"

for /f "usebackq tokens=1,* delims==" %%A in (`findstr /v "^#" ".env"`) do (
    if not "%%A"=="" set "%%A=%%B"
)

echo [%date% %time%] Starting vector DB reset >> scripts\vector_db_reset.log
".venv\Scripts\python.exe" scripts\build_vector_db.py --reset >> scripts\vector_db_reset.log 2>&1
set "RC=%errorlevel%"

if %RC% neq 0 (
    echo [%date% %time%] FAILED with exit code %RC% >> scripts\vector_db_reset.log
) else (
    echo [%date% %time%] Done >> scripts\vector_db_reset.log
)

del "scripts\reset_vector_db.lock"
exit /b %RC%
