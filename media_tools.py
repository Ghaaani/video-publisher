"""
media_tools.py - small helpers every part can use: running ffmpeg and downloading files.
"""
import shutil
from pathlib import Path


from config import BASE_DIR
from ffmpeg_tools import run_ffmpeg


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
    import requests
    response = requests.get(url, timeout=60, stream=True, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in response.iter_content(1 << 16):   # 1 << 16 = 65,536 bytes
            f.write(chunk)
    return dest
