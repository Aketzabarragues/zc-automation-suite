@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo [1/3] Sincronizando ramas remotas...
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

if not "%CHOICE%"=="" (
    call set "SELECTED=%%BRANCH_%CHOICE%%%"
    if "!SELECTED!"=="" (
        echo =========================================
        echo       OPCION NO VALIDA: %CHOICE%
        echo =========================================
        pause
        exit /b 1
    )
    if not "!SELECTED!"=="%CURRENT_BRANCH%" (
        git checkout "!SELECTED!" 2>nul || git checkout -b "!SELECTED!" "origin/!SELECTED!"
        if %ERRORLEVEL% NEQ 0 (
            echo =========================================
            echo       ERROR AL CAMBIAR A !SELECTED!
            echo =========================================
            pause
            exit /b 1
        )
        set "CURRENT_BRANCH=!SELECTED!"
    )
)

echo.
echo [2/3] Bajando ultimos commits de [%CURRENT_BRANCH%]...
git pull --ff-only origin "%CURRENT_BRANCH%"
if %ERRORLEVEL% NEQ 0 (
    echo =========================================
    echo       ERROR EN GIT PULL
    echo =========================================
    echo  Revisa si hay cambios locales sin guardar en Windows.
    pause
    exit /b 1
)

echo.
pause