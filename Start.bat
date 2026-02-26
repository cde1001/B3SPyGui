@echo off
cd /d "%~dp0"
setlocal enabledelayedexpansion

echo [1/5] Beende Python-Prozesse...
taskkill /F /IM python.exe 2>nul
if %errorlevel% equ 0 (
    echo       Python beendet.
) else (
    echo       Kein Python-Prozess aktiv.
)
timeout /t 2 /nobreak >nul

echo [2/5] Backup der Datenbank...
if exist "data\b3s_isms.db" (
    if not exist "backups" mkdir backups
    for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value ^| find "="') do set dt=%%I
    set BACKUP_NAME=b3s_isms_!dt:~0,8!_!dt:~8,4!.db
    copy /Y "data\b3s_isms.db" "backups\!BACKUP_NAME!" >nul
    echo       Backup: backups\!BACKUP_NAME!
) else (
    echo       Keine data\b3s_isms.db vorhanden, kein Backup noetig.
)

echo [3/5] Leere NiceGUI-Cache (.nicegui)...
if exist ".nicegui" (
    rd /s /q ".nicegui"
    echo       .nicegui geloescht.
) else (
    echo       Kein .nicegui-Ordner.
)

echo [4/5] Leere Python-Cache (__pycache__)...
for /d /r %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d" 2>nul
echo       __pycache__ geloescht.

echo [5/5] Starte App auf http://localhost:8080 ...
echo.
if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe -u main.py
) else (
    python -u main.py
)

pause
