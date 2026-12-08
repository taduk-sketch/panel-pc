@echo off
title Registro de actividad del HocicoOS
if exist "%USERPROFILE%\panel\registro.log" (
  powershell -NoProfile -Command "Get-Content '%USERPROFILE%\panel\registro.log' -Tail 40"
) else (
  echo Todavia no hay registro.
)
echo.
pause
