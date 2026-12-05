@echo off
rem Instalacao COMPLETA do PC do equipamento: Loja, MES, gateway e banco (servicos do Windows, sem Docker), o
rem supervisorio BlueplantX e os atalhos na area de trabalho. Pede permissao de administrador uma vez.
rem Opcoes: -SemSupervisorio -SoSupervisorio (PC separado, com -ServidorLojaMes IP) -Docker -SemAtalhos -ComServico -WhatIf.
rem Rodar de novo atualiza e completa (mantem o banco e a configuracao). Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\instalar.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
