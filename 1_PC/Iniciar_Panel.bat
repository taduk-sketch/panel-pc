@echo off
title Panel PC
cd /d "%USERPROFILE%\panel"
if not exist app.py (
  echo No encuentro app.py en %USERPROFILE%\panel
  pause
  exit /b
)
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do set IP=%%a
set IP=%IP: =%
echo ==========================================
echo   PANEL PC - FUNCIONANDO
echo ==========================================
echo.
echo   En el movil abre Chrome y escribe:
echo.
echo       http://%IP%:5000
echo.
echo   Para parar el panel: Ctrl + C o cierra esta ventana
echo ==========================================
echo.
start "" cmd /c "timeout /t 3 >nul & start http://localhost:5000"
py app.py
pause
