@echo off
setlocal EnableDelayedExpansion
title PersonalPlanner - Disinstallazione

echo.
echo ============================================
echo   PersonalPlanner - Disinstallazione
echo ============================================
echo.
echo ATTENZIONE: questa operazione rimuove l'app
echo e tutti i dati salvati (note, diario, ecc.)
echo.
set /p CONFIRM=Sei sicuro? Digita SI per confermare: 
if /i not "%CONFIRM%"=="SI" (
    echo Operazione annullata.
    pause
    exit /b 0
)

echo.
echo [1/5] Chiusura PersonalPlanner...
taskkill /F /IM pythonw.exe /T >nul 2>&1
taskkill /F /IM python.exe /T >nul 2>&1
timeout /t 2 /nobreak >nul

echo [2/5] Rimozione avvio automatico...
reg delete "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v "PersonalPlanner" /f >nul 2>&1
echo       OK.

echo [3/5] Rimozione collegamento Desktop...
if exist "%USERPROFILE%\Desktop\PersonalPlanner.lnk" (
    del "%USERPROFILE%\Desktop\PersonalPlanner.lnk"
    echo       Collegamento rimosso.
) else (
    echo       Collegamento non trovato.
)

echo [4/5] Rimozione variabili ambiente...
reg delete "HKCU\Environment" /v "PERSONALPLANNER_HOME" /f >nul 2>&1
reg delete "HKCU\Environment" /v "PERSONALPLANNER_PYTHON" /f >nul 2>&1
echo       OK.

echo [5/5] Eliminazione file...
set INSTALL_DIR=%LOCALAPPDATA%\PersonalPlanner
if exist "%INSTALL_DIR%" (
    rmdir /S /Q "%INSTALL_DIR%"
    if exist "%INSTALL_DIR%" (
        echo       Alcuni file ancora in uso. Riavvia il PC e riesegui.
    ) else (
        echo       Cartella rimossa: %INSTALL_DIR%
    )
) else (
    echo       Nessuna installazione trovata.
)

echo.
echo ============================================
echo   PersonalPlanner rimosso completamente.
echo ============================================
echo.
pause
