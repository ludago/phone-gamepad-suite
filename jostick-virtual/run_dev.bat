@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo No existe el entorno virtual. Ejecuta build.ps1 primero.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" run.py --debug %*

