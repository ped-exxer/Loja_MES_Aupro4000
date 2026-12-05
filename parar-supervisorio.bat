@echo off
rem Para o supervisorio BlueplantX da AUPRO4000 neste PC (servico ou Runtime aberto pelo usuario).
rem Opcoes: -Remover (tira a partida automatica) -RemoverFirewall -WhatIf. Detalhes: docs\supervisorio.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\parar-supervisorio.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
