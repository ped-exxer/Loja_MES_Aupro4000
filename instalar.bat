@echo off
rem Instala e sobe a Loja e o MES da AUPRO4000 (Docker Desktop) e libera o acesso da rede.
rem Pede permissao de administrador so para o firewall. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\instalar.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
