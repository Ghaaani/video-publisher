@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto fail
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys;sys.exit(sys.version_info < (3,10))" || goto fail
"%PY%" -c "import requests;from ffmpeg_tools import ffmpeg_binary;ffmpeg_binary()" >nul 2>&1
if errorlevel 1 (
  "%PY%" -m pip install -r requirements.txt imageio-ffmpeg==0.6.0 || goto fail
)
"%PY%" main.py studio || goto fail
exit /b 0
:fail
echo Check Python 3.10+, the py launcher, and your connection during first setup.
pause
exit /b 1
