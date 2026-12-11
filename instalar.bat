@echo off
rem Instala o Anki Audio Generator e o que ele precisa.
cd /d "%~dp0"
python instalar.py %*
if errorlevel 1 pause
