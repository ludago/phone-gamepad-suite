@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

where git >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Git no esta instalado o no esta en el PATH.
  pause
  exit /b 1
)

echo Actualizando desde GitHub...
git pull --rebase
if errorlevel 1 (
  echo [ERROR] No se pudo actualizar. Si hay conflictos, revisalos manualmente.
  pause
  exit /b 1
)

echo.
echo Listo. Repositorio actualizado.
pause
endlocal
