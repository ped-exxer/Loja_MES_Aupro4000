@echo off
rem Registra o servidor MCP do BlueplantX no Claude Code (escopo de usuario, vale para qualquer pasta).
rem Opcoes: -Caminho -Host -Porta -Usuario -Senha. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\configurar-mcp-blueplant.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
