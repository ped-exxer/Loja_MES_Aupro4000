@echo off
rem Instala a Loja e o MES da AUPRO4000. Sem opcao (ou -Servidor): servicos do Windows, sem Docker (pacote offline;
rem pede permissao de administrador uma vez). -Supervisorio: supervisorio BlueplantX. -Docker: modo antigo (Docker Desktop).
rem Rodar de novo atualiza e mantem o banco e a configuracao. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\instalar.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
