@echo off
rem Para a Loja e o MES da AUPRO4000. Os dados (volume do banco) ficam guardados.
cd /d "%~dp0"
docker compose down
echo.
echo Parado. Os dados ficam guardados; para subir de novo, rode o instalar.bat.
pause
