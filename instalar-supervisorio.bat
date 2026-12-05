@echo off
rem So o supervisorio BlueplantX da AUPRO4000, num PC separado da Loja/MES (o mesmo que instalar.bat -SoSupervisorio).
rem No PC do equipamento (tudo junto), use o instalar.bat sem opcao.
rem Opcoes: -ServidorLojaMes IP -ComServico -SemFirewall -SemAtalhos -Substituir -WhatIf. Detalhes: docs\supervisorio.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\instalar.ps1" -SoSupervisorio %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
