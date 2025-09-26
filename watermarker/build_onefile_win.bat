@echo off
REM Build single-file Watermarker.exe
SETLOCAL ENABLEDELAYEDEXPANSION
IF NOT EXIST venv (python -m venv venv)
CALL venv\Scripts\activate
pip install --upgrade pip >nul
pip install -r requirements.txt pyinstaller >nul

REM Clean previous build
IF EXIST build (rmdir /s /q build)
IF EXIST dist (rmdir /s /q dist)

pyinstaller --noconfirm --onefile ^
  --name Watermarker ^
  --add-data "watermarker/templates;watermarker/templates" ^
  --hidden-import Pillow ^
  -w watermarker/app.py

IF EXIST dist\Watermarker.exe (
  ECHO === Build Success: dist\Watermarker.exe ===
) ELSE (
  ECHO !!! Build Failed, check above logs !!!
)
ENDLOCAL
