"""
media_tools.py - small helpers every part can use: running ffmpeg and downloading files.
"""
import shutil
import subprocess
from pathlib import Path

import requests

from config import BASE_DIR


def run_ffmpeg(args):
    """Run ffmpeg with a list of arguments. Raise an error with ffmpeg's own message if it fails."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + [str(a) for a in args]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        raise RuntimeError("ffmpeg is not installed or not on PATH (check `ffmpeg -version`).")
    if result.returncode != 0:
        raise RuntimeError("ffmpeg said: " + result.stderr.strip()[-300:])


def download(url, dest, media_type):
    """
    Get the media at `url` and save it as `dest` (the extension is chosen here).
    Handles three cases: a file on this computer, an HLS stream (.m3u8), a normal web link.
    Returns the path of the saved file.
    """
    url = url.strip().strip('"')

    # 1) Not a web address: a file on this computer (name in the project folder, or a full path)
    if not url.lower().startswith(("http://", "https://")):
        local = Path(url.replace("file:///", ""))
        if not local.is_absolute():
            local = BASE_DIR / local
        if not local.exists():
            raise FileNotFoundError(f"local file not found: {local}")
        dest = dest.with_suffix(local.suffix)
        shutil.copy(local, dest)
        return dest

    # 2) HLS stream (how Pinterest serves most videos): ffmpeg fetches and joins the pieces
    if ".m3u8" in url:
        dest = dest.with_suffix(".mp4")
        run_ffmpeg(["-i", url, "-c", "copy", dest])
        return dest

    # 3) Normal link: download it in chunks so big files don't fill the memory
    ext = Path(url.split("?")[0]).suffix or (".mp4" if media_type == "video" else ".jpg")
    dest = dest.with_suffix(ext)
    response = requests.get(url, timeout=60, stream=True, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in response.iter_content(1 << 16):   # 1 << 16 = 65,536 bytes
            f.write(chunk)
    return dest
