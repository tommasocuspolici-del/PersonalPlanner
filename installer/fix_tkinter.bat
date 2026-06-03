@echo off
setlocal EnableDelayedExpansion
title PersonalPlanner - Fix dipendenze

set LOG=%TEMP%\PersonalPlanner_fix.log
echo Fix avviato %DATE% %TIME% > "%LOG%"

echo.
echo ============================================
echo   PersonalPlanner - Fix dipendenze
echo ============================================
echo.
echo Risolve: ModuleNotFoundError (tkinter, PIL, ecc.)
echo Log: %LOG%
echo.

set INSTALL_DIR=%LOCALAPPDATA%\PersonalPlanner
set PYTHON_EXE=

:: Rimuovi python_env embedded se presente
if exist "%INSTALL_DIR%\python_env" (
    echo Rimozione Python embedded incompatibile...
    rmdir /S /Q "%INSTALL_DIR%\python_env" >nul 2>&1
    echo [FIX] python_env rimosso >> "%LOG%"
)

:: Cerca Python con tkinter
echo Ricerca Python di sistema...

python --version >nul 2>&1
if not errorlevel 1 (
    python -c "import tkinter" >nul 2>&1
    if not errorlevel 1 (
        for /f "usebackq tokens=*" %%i in (`python -c "import sys; print(sys.executable)"`) do set PYTHON_EXE=%%i
        echo Trovato: !PYTHON_EXE!
        echo [FIX] Python PATH: !PYTHON_EXE! >> "%LOG%"
        goto FOUND
    )
)

for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import tkinter" >nul 2>&1
        if not errorlevel 1 (
            set PYTHON_EXE=%%D\python.exe
            echo Trovato: %%D\python.exe
            echo [FIX] Python AppData: %%D >> "%LOG%"
            goto FOUND
        )
    )
)

for /d %%D in ("C:\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import tkinter" >nul 2>&1
        if not errorlevel 1 (
            set PYTHON_EXE=%%D\python.exe
            echo Trovato: %%D\python.exe
            echo [FIX] Python C:\: %%D >> "%LOG%"
            goto FOUND
        )
    )
)

echo.
echo Python con tkinter non trovato.
echo Esegui install.bat per installare Python 3.12.
echo [FIX] ERRORE: Python non trovato >> "%LOG%"
pause
exit /b 1

:FOUND
echo.
echo Aggiornamento pip...
"%PYTHON_EXE%" -m pip install --upgrade pip --quiet --no-warn-script-location
echo [FIX] pip: errorlevel=%ERRORLEVEL% >> "%LOG%"

echo Installazione/aggiornamento dipendenze...
set DEPS=customtkinter pillow requests winotify caldav keyring matplotlib pyglet
for %%D in (%DEPS%) do (
    echo   %%D...
    "%PYTHON_EXE%" -m pip install --upgrade %%D --quiet --no-warn-script-location
    echo [FIX] %%D: errorlevel=%ERRORLEVEL% >> "%LOG%"
)

:: Aggiorna launcher con il Python corretto
for %%F in ("%PYTHON_EXE%") do set PYTHON_DIR=%%~dpF
set PYTHONW_EXE=%PYTHON_DIR%pythonw.exe
if not exist "%PYTHONW_EXE%" set PYTHONW_EXE=%PYTHON_EXE%

set LAUNCHER=%INSTALL_DIR%\PersonalPlanner.bat
(
echo @echo off
echo cd /d "%INSTALL_DIR%"
echo start "" "%PYTHONW_EXE%" "%INSTALL_DIR%\main.py"
) > "%LAUNCHER%"

set SHORTCUT=%USERPROFILE%\Desktop\PersonalPlanner.lnk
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
del "%VBS%" >nul 2>&1

reg add "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v "PersonalPlanner" /t REG_SZ /d "\"%LAUNCHER%\"" /f >nul 2>&1

:: Test
echo.
echo Test finale...
"%PYTHON_EXE%" -c "import tkinter, PIL, matplotlib; print('OK')" >nul 2>&1
if errorlevel 1 (
    echo ATTENZIONE: alcune dipendenze mancano ancora.
    echo Controlla il log: %LOG%
    echo [FIX] TEST FALLITO >> "%LOG%"
) else (
    echo Test superato - tutto OK.
    echo [FIX] TEST OK >> "%LOG%"
)

echo.
echo ============================================
echo   Fix completato!
echo   Log: %LOG%
echo ============================================
echo.
set /p LAUNCH=Avviare PersonalPlanner adesso? (S/N): 
if /i "%LAUNCH%"=="S" start "" "%LAUNCHER%"
echo.
pause
