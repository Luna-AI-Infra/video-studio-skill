@echo off
setlocal DisableDelayedExpansion
set "TTS_PYTHON=python"
if exist "%~dp0models\python.local.txt" set /p "TTS_PYTHON="<"%~dp0models\python.local.txt"
if exist "%~dp0.venv\Scripts\python.exe" set "TTS_PYTHON=%~dp0.venv\Scripts\python.exe"
"%TTS_PYTHON%" "%~dp0scripts\tts.py" %*
exit /b %errorlevel%
