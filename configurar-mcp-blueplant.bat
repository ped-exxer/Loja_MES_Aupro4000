@echo off
rem Registra os servidores MCP do BlueplantX (Runtime e Designer) no Claude Code (escopo de usuario, vale para qualquer pasta).
rem Opcoes: -Caminho -Host -Porta -Usuario -Senha -SemDesigner. Detalhes: docs\instalacao.md
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\configurar-mcp-blueplant.ps1" %*
set CODIGO=%ERRORLEVEL%
echo.
pause
exit /b %CODIGO%
