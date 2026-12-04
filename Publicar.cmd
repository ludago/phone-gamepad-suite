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

git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Esta carpeta no es un repositorio Git.
  pause
  exit /b 1
)

git add -A
git diff --cached --quiet
if not errorlevel 1 (
  echo No hay cambios para publicar.
  pause
  exit /b 0
)

set "MSG="
set /p "MSG=Mensaje del cambio (Enter = Actualizacion): "
if not defined MSG set "MSG=Actualizacion"

git commit -m "%MSG%"
if errorlevel 1 (
  echo [ERROR] No se pudo crear el commit.
  pause
  exit /b 1
)

git push
if errorlevel 1 (
  echo [ERROR] No se pudo subir a GitHub. Revisa tu conexion y permisos.
  pause
  exit /b 1
)

echo.
echo Listo. Cambios publicados en GitHub.
pause
endlocal
