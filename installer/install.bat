@echo off
setlocal EnableDelayedExpansion

title PersonalPlanner - Installer v1.4

set LOG=%TEMP%\PersonalPlanner_install.log
echo Inizio installazione %DATE% %TIME% > "%LOG%"

echo.
echo ============================================
echo   PersonalPlanner v1.4 - Installazione
echo ============================================
echo.
echo Log errori: %LOG%
echo.

:: [1/7] Architettura
echo [1/7] Rilevamento sistema...
set ARCH=amd64
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set ARCH=arm64
if "%PROCESSOR_ARCHITECTURE%"=="x86"   set ARCH=win32
echo       Architettura: %ARCH%
echo [1/7] Arch=%ARCH% >> "%LOG%"

:: [2/7] Cartella installazione
echo [2/7] Preparazione cartella...
set INSTALL_DIR=%LOCALAPPDATA%\PersonalPlanner
echo [2/7] INSTALL_DIR=%INSTALL_DIR% >> "%LOG%"

if exist "%INSTALL_DIR%\data" (
    echo       Backup dati utente...
    xcopy /E /I /Y /Q "%INSTALL_DIR%\data" "%TEMP%\PP_backup\" >nul 2>&1
    set HAS_BACKUP=1
    echo [2/7] Backup OK >> "%LOG%"
)
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
echo       Copia file...
xcopy /E /I /Y /Q "..\*" "%INSTALL_DIR%\" >nul 2>&1
echo [2/7] Copia file: err=%ERRORLEVEL% >> "%LOG%"
if defined HAS_BACKUP (
    xcopy /E /I /Y /Q "%TEMP%\PP_backup\" "%INSTALL_DIR%\data\" >nul 2>&1
    rmdir /S /Q "%TEMP%\PP_backup" >nul 2>&1
)
echo       Fatto.

:: [3/7] Ricerca Python con tkinter
echo [3/7] Ricerca Python...
set PYTHON_EXE=

python --version >nul 2>&1
if not errorlevel 1 (
    python -c "import tkinter" >nul 2>&1
    if not errorlevel 1 (
        for /f "usebackq tokens=*" %%i in (`python -c "import sys; print(sys.executable)"`) do set PYTHON_EXE=%%i
        echo       Trovato nel PATH: !PYTHON_EXE!
        echo [3/7] Python PATH: !PYTHON_EXE! >> "%LOG%"
        goto PYTHON_OK
    )
)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import tkinter" >nul 2>&1
        if not errorlevel 1 (
            set PYTHON_EXE=%%D\python.exe
            echo       Trovato: %%D\python.exe
            echo [3/7] Python AppData: %%D >> "%LOG%"
            goto PYTHON_OK
        )
    )
)
for /d %%D in ("C:\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import tkinter" >nul 2>&1
        if not errorlevel 1 (
            set PYTHON_EXE=%%D\python.exe
            echo       Trovato: %%D\python.exe
            echo [3/7] Python C:\: %%D >> "%LOG%"
            goto PYTHON_OK
        )
    )
)

:: [4/7] Download Python 3.12
echo [4/7] Download Python 3.12...
echo [4/7] Download Python... >> "%LOG%"
if "%ARCH%"=="amd64" set PY_URL=https://www.python.org/ftp/python/3.12.3/python-3.12.3-amd64.exe
if "%ARCH%"=="arm64" set PY_URL=https://www.python.org/ftp/python/3.12.3/python-3.12.3-arm64.exe
if "%ARCH%"=="win32" set PY_URL=https://www.python.org/ftp/python/3.12.3/python-3.12.3.exe

set PY_SETUP=%TEMP%\python_setup.exe
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_SETUP%' -UseBasicParsing"
if errorlevel 1 (
    echo ERRORE: Download Python fallito. Controlla internet.
    echo [4/7] ERRORE download >> "%LOG%"
    pause
    exit /b 1
)
echo       Installazione Python (attendi)...
start /wait "" "%PY_SETUP%" /quiet InstallAllUsers=0 PrependPath=1 Include_tcl=1 Include_tk=1 Include_pip=1 Include_launcher=0
echo [4/7] Installer Python: err=%ERRORLEVEL% >> "%LOG%"
del "%PY_SETUP%" >nul 2>&1

set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%PATH%"

for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import tkinter" >nul 2>&1
        if not errorlevel 1 set PYTHON_EXE=%%D\python.exe
    )
)
if not defined PYTHON_EXE (
    echo ERRORE: Python non trovato dopo installazione. Riavvia il PC.
    echo [4/7] ERRORE: Python non trovato post-install >> "%LOG%"
    pause
    exit /b 1
)
echo       Python: %PYTHON_EXE%

:PYTHON_OK
echo [OK] Python: %PYTHON_EXE% >> "%LOG%"

:: [5/7] pip + dipendenze
echo [5/7] Aggiornamento dipendenze...
"%PYTHON_EXE%" -m pip install --upgrade pip --quiet --no-warn-script-location
for %%D in (customtkinter pillow requests winotify caldav keyring matplotlib pyglet) do (
    echo       %%D...
    "%PYTHON_EXE%" -m pip install --upgrade %%D --quiet --no-warn-script-location
    echo [5/7] %%D err=%ERRORLEVEL% >> "%LOG%"
)
echo       Fatto.

:: [6/7] Launcher + collegamento Desktop
echo [6/7] Creazione launcher...
echo [6/7] Creazione launcher >> "%LOG%"

for %%F in ("%PYTHON_EXE%") do set PYTHON_DIR=%%~dpF
set PYTHONW_EXE=%PYTHON_DIR%pythonw.exe
if not exist "%PYTHONW_EXE%" set PYTHONW_EXE=%PYTHON_EXE%
echo [6/7] PYTHONW=%PYTHONW_EXE% >> "%LOG%"

set LAUNCHER=%INSTALL_DIR%\PersonalPlanner.bat
(
echo @echo off
echo cd /d "%INSTALL_DIR%"
echo start "" "%PYTHONW_EXE%" "%INSTALL_DIR%\main.py"
) > "%LAUNCHER%"
echo [6/7] Launcher creato: %LAUNCHER% >> "%LOG%"

:: Collegamento Desktop tramite script VBS (piu stabile di PowerShell inline)
set DESKTOP=%USERPROFILE%\Desktop
set SHORTCUT=%DESKTOP%\PersonalPlanner.lnk
set ICO=%INSTALL_DIR%\assets\PersonalPlanner.ico
set VBS=%TEMP%\make_shortcut.vbs

(
echo Set ws = CreateObject("WScript.Shell"^)
echo Set sc = ws.CreateShortcut("%SHORTCUT%"^)
echo sc.TargetPath = "%LAUNCHER%"
echo sc.WorkingDirectory = "%INSTALL_DIR%"
echo sc.Description = "PersonalPlanner"
echo If Len("%ICO%"^) > 0 Then sc.IconLocation = "%ICO%"
echo sc.Save
) > "%VBS%"

cscript //nologo "%VBS%"
echo [6/7] Shortcut VBS: err=%ERRORLEVEL% >> "%LOG%"
del "%VBS%" >nul 2>&1

if exist "%SHORTCUT%" (
    echo       Collegamento Desktop creato.
    echo [6/7] Shortcut OK >> "%LOG%"
) else (
    echo       ATTENZIONE: collegamento non creato, crea manualmente da %LAUNCHER%
    echo [6/7] Shortcut MANCANTE >> "%LOG%"
)

:: [7/7] Avvio automatico
echo [7/7] Avvio automatico...
reg add "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v "PersonalPlanner" /t REG_SZ /d "\"%LAUNCHER%\"" /f >nul 2>&1
echo [7/7] Avvio auto: err=%ERRORLEVEL% >> "%LOG%"
echo       OK.

:: Test finale
echo.
echo Test dipendenze...
"%PYTHON_EXE%" -c "import tkinter, PIL, matplotlib; print('OK')" >nul 2>&1
if errorlevel 1 (
    echo ATTENZIONE: alcune dipendenze potrebbero mancare. Vedi: %LOG%
    echo [TEST] FALLITO >> "%LOG%"
) else (
    echo Test superato.
    echo [TEST] OK >> "%LOG%"
)

echo.
echo ============================================
echo   Installazione completata!
echo   Collegamento sul Desktop: PersonalPlanner
echo   Log: %LOG%
echo ============================================
echo.
echo Installazione completata %DATE% %TIME% >> "%LOG%"

set /p LAUNCH=Avviare PersonalPlanner adesso? (S/N): 
if /i "%LAUNCH%"=="S" (
    echo Avvio...
    start "" "%LAUNCHER%"
)
echo.
pause
