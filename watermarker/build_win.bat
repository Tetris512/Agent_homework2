@echo off
REM Simple Windows build script for Watermarker
SETLOCAL ENABLEDELAYEDEXPANSION

IF NOT EXIST venv (python -m venv venv)
CALL venv\Scripts\activate
pip install --upgrade pip >nul
pip install -r requirements.txt pyinstaller >nul

REM Build single-folder distribution (faster startup than onefile for PySide6)
pyinstaller --noconfirm --name Watermarker ^
  --add-data "watermarker/templates;watermarker/templates" ^
  --hidden-import Pillow ^
  -w watermarker/app.py

ECHO Build finished. Dist located in dist\Watermarker
ENDLOCAL
