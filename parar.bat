@echo off
rem Para a Loja e o MES da AUPRO4000 (servicos do Windows; com -Docker, os conteineres). Os dados ficam guardados.
rem Codigo de saida: 0 parado (ou nada para parar), 1 erro, 2 Docker nao esta rodando. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\parar.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
