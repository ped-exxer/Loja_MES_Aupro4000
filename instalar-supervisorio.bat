@echo off
rem Instala o supervisorio BlueplantX da AUPRO4000 no PC da bancada: solucao, partida automatica, firewall e teste do CLP.
rem Pede permissao de administrador so para o servico e o firewall.
rem Opcoes: -ServidorLojaMes IP -SemServico -SemFirewall -Substituir -WhatIf. Detalhes: docs\supervisorio.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\instalar-supervisorio.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
