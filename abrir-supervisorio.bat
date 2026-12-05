@echo off
rem Abre as telas do supervisorio BlueplantX da AUPRO4000 (espera o Runtime na porta 3101).
powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0scripts\abrir-supervisorio.ps1" %*
