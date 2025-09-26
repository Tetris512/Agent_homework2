@echo off
REM Slim down PyInstaller directory-mode dist folder to reduce size.
REM Usage: run after build_win.bat produced dist\Watermarker

set DIST_DIR=dist\Watermarker
if not exist %DIST_DIR% (
  echo Folder %DIST_DIR% not found. Run build_win.bat first.
  exit /b 1
)

echo Removing unused PySide6 modules...
for %%M in (Qt3DCore Qt3DRender Qt3DInput Qt3DLogic Qt3DAnimation QtCharts QtDataVisualization QtNetwork QtSql QtTest QtConcurrent QtWebEngineCore QtWebEngineWidgets QtWebSockets QtPositioning QtLocation QtMultimedia QtMultimediaWidgets QtPdf QtSensors QtStateMachine QtHelp) do (
  if exist %DIST_DIR%\PySide6\%%M.* del /q %DIST_DIR%\PySide6\%%M.* >nul 2>&1
  if exist %DIST_DIR%\PySide6\%%M rd /s /q %DIST_DIR%\PySide6\%%M >nul 2>&1
)

echo Removing translations (keeping only zh_CN and en)...
if exist %DIST_DIR%\PySide6\translations (
  pushd %DIST_DIR%\PySide6\translations
  for %%F in (*.qm) do (
    echo %%F | findstr /i /r ".*zh_CN.*\|.*en.*" >nul || del /q %%F
  )
  popd
)

echo Removing debug symbol files (.pdb) if any...
for /r %DIST_DIR% %%F in (*.pdb) do del /q "%%F" >nul 2>&1

echo Optionally strip duplicate DLL copies (skipped by default)
REM You can manually inspect large DLLs with: for /r %DIST_DIR% %%%%F in (*.dll) do @echo %%~zF %%F | sort /r

echo Generate new zip archive Watermarker-win64-slim.zip ...
if exist Watermarker-win64-slim.zip del /q Watermarker-win64-slim.zip
powershell Compress-Archive -Path "%DIST_DIR%" -DestinationPath Watermarker-win64-slim.zip

echo SHA256 checksums:
powershell Get-FileHash Watermarker-win64-slim.zip -Algorithm SHA256 | ForEach-Object { $_.Hash + '  Watermarker-win64-slim.zip' }

echo Done.
exit /b 0