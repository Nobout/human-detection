@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

set "APP_NAME=HumanDetection"
set "VENV_DIR=%~dp0.venv"
set "PYINSTALLER=%VENV_DIR%\Scripts\pyinstaller.exe"
set "MODEL_FILE=%~dp0yolo26x.pt"
set "DIST_DIR=%~dp0dist\%APP_NAME%"

if not exist "%PYINSTALLER%" (
    echo [ERREUR] PyInstaller introuvable dans : "%PYINSTALLER%"
    echo Installez-le d'abord : .venv\Scripts\pip install pyinstaller
    exit /b 1
)

echo === Build de %APP_NAME%.exe (--onedir --console) ===
"%PYINSTALLER%" ^
    --noconfirm ^
    --clean ^
    --onedir ^
    --console ^
    --name "%APP_NAME%" ^
    --collect-data ultralytics ^
    --collect-submodules dxcam ^
    --hidden-import cv2 ^
    --exclude-module PySide6.QtWebEngineCore ^
    --exclude-module PySide6.QtWebEngineWidgets ^
    --exclude-module PySide6.QtWebEngineQuick ^
    --exclude-module PySide6.QtPdf ^
    --exclude-module PySide6.QtPdfWidgets ^
    main.py

if errorlevel 1 (
    echo [ERREUR] Echec de la compilation PyInstaller.
    exit /b 1
)

if exist "%MODEL_FILE%" (
    echo === Copie de yolo26x.pt dans "%DIST_DIR%" ===
    copy /Y "%MODEL_FILE%" "%DIST_DIR%\yolo26x.pt" >nul
    if errorlevel 1 (
        echo [ERREUR] Impossible de copier yolo26x.pt.
        exit /b 1
    )
) else (
    echo [AVERTISSEMENT] "%MODEL_FILE%" introuvable. Placez-le a cote de %APP_NAME%.exe avant lancement.
)

echo === Build termine avec succes ===
echo Executable : "%DIST_DIR%\%APP_NAME%.exe"
endlocal
