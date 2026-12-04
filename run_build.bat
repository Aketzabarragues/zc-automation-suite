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
echo [3/3] Compilando ejecutable desde [%CURRENT_BRANCH%]...
if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe build_exe.py
) else (
    python build_exe.py
)
set BUILD_RC=%ERRORLEVEL%
echo.
if %BUILD_RC% NEQ 0 (
    echo =========================================
    echo       BUILD FALLO (codigo %BUILD_RC%)
    echo =========================================
    echo  Revisa el output de arriba. Causas habituales:
    echo    - Python 3.12/3.13/3.14 no esta instalado.
    echo    - PyInstaller no instalado (pip install -e ".[build]").
    echo    - Wheel de Siemens no instalada (ver docs\INSTALAR.md).
    echo    - Node.js no instalado o npm no esta en el PATH.
    echo    - npm ci / npm run build han fallado.
) else (
    echo =========================================
    echo       BUILD OK [%CURRENT_BRANCH%]
    echo =========================================
    echo  El ejecutable esta en dist\zc_automation_suite.exe
)
echo.
pause