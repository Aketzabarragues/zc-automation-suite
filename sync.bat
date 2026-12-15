@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo [1/4] Sincronizando ramas remotas...
git fetch --all --prune
if %ERRORLEVEL% NEQ 0 (
    echo =========================================
    echo       ERROR EN GIT FETCH
    echo =========================================
    pause
    exit /b 1
)

for /f "delims=" %%i in ('git rev-parse --abbrev-ref HEAD') do set CURRENT_BRANCH=%%i

set COUNT=0
echo.
echo Ramas disponibles en origin:
for /f "tokens=*" %%b in ('git for-each-ref --format="%%(refname:short)" refs/remotes/origin') do (
    set "RAW=%%b"
    if not "!RAW!"=="origin/HEAD" (
        set /a COUNT+=1
        set "BRANCH_!COUNT!=!RAW:origin/=!"
        call set "BNAME=%%BRANCH_!COUNT!%%"
        if "!BNAME!"=="%CURRENT_BRANCH%" (
            echo   [!COUNT!] !BNAME!  ^(actual^)
        ) else (
            echo   [!COUNT!] !BNAME!
        )
    )
)

echo.
set "CHOICE="
set /p CHOICE="Elige numero (1-%COUNT%) o pulsa ENTER para [%CURRENT_BRANCH%]: "

set "TARGET=%CURRENT_BRANCH%"
if not "%CHOICE%"=="" (
    call set "SELECTED=%%BRANCH_%CHOICE%%%"
    if "!SELECTED!"=="" (
        echo =========================================
        echo       OPCION NO VALIDA: %CHOICE%
        echo =========================================
        pause
        exit /b 1
    )
    set "TARGET=!SELECTED!"
)

echo.
echo [2/4] Alineando con origin (equipo espejo: se descarta lo local)...
git reset --hard >nul
git clean -fd
if not "%TARGET%"=="%CURRENT_BRANCH%" (
    git checkout "!TARGET!" 2>nul || git checkout -b "!TARGET!" "origin/!TARGET!"
    if !ERRORLEVEL! NEQ 0 (
        echo =========================================
        echo       ERROR AL CAMBIAR A !TARGET!
        echo =========================================
        pause
        exit /b 1
    )
)
echo   !TARGET! -^> origin/!TARGET!
git reset --hard "origin/!TARGET!"
if !ERRORLEVEL! NEQ 0 (
    echo =========================================
    echo       ERROR AL ALINEAR CON origin/!TARGET!
    echo =========================================
    pause
    exit /b 1
)
for /f "tokens=*" %%b in ('git for-each-ref --format="%%(refname:short)" refs/heads') do (
    if not "%%b"=="!TARGET!" (
        git rev-parse --verify --quiet "refs/remotes/origin/%%b" >nul 2>&1
        if not errorlevel 1 (
            echo   %%b -^> origin/%%b
            git branch -f "%%b" "origin/%%b"
        )
    )
)

echo.
cd /d "%~dp0frontend"
echo [3/4] Instalando dependencias en frontend...
call npm install
if errorlevel 1 (
    echo ERROR al ejecutar npm install. Revisa que Node.js este instalado.
    pause
    exit /b 1
)
echo [4/4] Compilando frontend (npm run build)...
call npm run build
if errorlevel 1 (
    echo ERROR al compilar el frontend.
    pause
    exit /b 1
)

echo.
pause