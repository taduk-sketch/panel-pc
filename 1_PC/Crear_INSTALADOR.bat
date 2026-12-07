@echo off
title Crear PanelPC_Instalador.exe
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Crear_INSTALADOR.ps1"
echo.
pause
