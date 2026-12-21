"""Build an offline-capable, studio-only Python zipapp and Windows starter kit."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import zipapp

ROOT = Path(__file__).resolve().parents[1]
# Deliberately leave out search, account settings, tokens, CSV files and publishers.
FILES = [
    "ffmpeg_tools.py",
    "publishers/__init__.py",
    "publishers/base.py",
    "studio/__init__.py",
    "studio/render.py",
    "studio/server.py",
    "studio/static/index.html",
    "studio/static/studio.css",
    "studio/static/studio.js",
    "studio/static/sample.js",
    "studio/static/mark.svg",
]
CONFIG = """from pathlib import Path
import sys
READY_DIR = Path(sys.argv[0]).resolve().parent / "ready_to_post"
PHOTO_SECONDS = 8
TIKTOK_MAX_CAPTION = 2000
"""
ENTRY = """import sys
from studio.server import serve
serve(open_browser="--no-browser" not in sys.argv)
"""
LAUNCH = r"""@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || goto fail
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys;sys.exit(sys.version_info < (3,10))" || goto fail
where ffmpeg >nul 2>&1
if errorlevel 1 (
    "%PY%" -c "import imageio_ffmpeg" >nul 2>&1
    if errorlevel 1 (
        "%PY%" -m pip install --only-binary=:all: imageio-ffmpeg==0.6.0 || goto fail
    )
)
"%PY%" VideoPublisher.pyz || goto fail
exit /b 0
:fail
echo Check Python 3.10 or newer with the py launcher. First setup may require internet.
pause
exit /b 1
"""


def build(dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp) / "app"
        for name in FILES:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        (work / "config.py").write_text(CONFIG, encoding="utf-8")
        (work / "__main__.py").write_text(ENTRY, encoding="utf-8")
        app = Path(tmp) / "VideoPublisher.pyz"
        zipapp.create_archive(work, app, compressed=True)
        with ZipFile(dest, "w", compression=ZIP_DEFLATED) as z:
            z.write(app, app.name)
            z.writestr("START_STUDIO.cmd", LAUNCH.replace("\n", "\r\n"))
            z.write(ROOT / "docs/GUIDE_FR.md", "GUIDE_FR.md")
            z.write(ROOT / "docs/studio.jpg", "Studio.jpg")
            z.writestr(
                "START_HERE.txt",
                "Video Publisher Studio\r\n\r\n"
                "1. Extract this folder to a writable location. Install Python 3.10+ with the py launcher.\r\n"
                "2. Double-click START_STUDIO.cmd. Allow the first installation to finish.\r\n"
                "3. Click Load sample or choose your own file. Review permissions before export.\r\n"
                "4. Find the results in ready_to_post\\studio. Nothing uploads to social accounts.\r\n"
                "5. Close the studio with Ctrl+C in the terminal.\r\n\r\n"
                "On macOS or Linux install FFmpeg and run python3 VideoPublisher.pyz.\r\n"
                "Pour le guide en français, consultez GUIDE_FR.md.\r\n",
            )
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", nargs="?", default="dist/VideoPublisher_Studio.zip")
    print(build(parser.parse_args().dest))
