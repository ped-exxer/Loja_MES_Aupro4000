@echo off
rem Remove os servicos, as regras do firewall, os atalhos da area de trabalho e o programa da AUPRO4000. Os dados (banco, configuracao, logs,
rem backups em C:\ProgramData\AUPRO4000) ficam; -ApagarDados apaga tambem (pede para digitar APAGAR).
rem Codigo de saida: 0 desinstalado, 1 erro, 2 cancelado. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\desinstalar.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
