@echo off
rem Exporta as bases da Loja e do MES (instalacao nativa) para C:\ProgramData\AUPRO4000\backup\<data-hora>.
rem Restaurar: instalar.bat -Restaurar <pasta>. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\backup.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
