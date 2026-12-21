"""Run FFmpeg locally with fixed arguments and without a shell."""

import shutil
import subprocess


def ffmpeg_binary():
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        from imageio_ffmpeg import get_ffmpeg_exe

        return get_ffmpeg_exe()
    except (ImportError, RuntimeError) as exc:
        raise RuntimeError("Install FFmpeg or use START_STUDIO.cmd.") from exc


def run_ffmpeg(args):
    """Run ffmpeg with a list of arguments. Raise an error with ffmpeg's own message if it fails."""
    cmd = [ffmpeg_binary(), "-nostdin", "-y", "-loglevel", "error"] + [
        str(a) for a in args
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
    except FileNotFoundError:
        raise RuntimeError(
            "ffmpeg is not installed or not on PATH (check `ffmpeg -version`)."
        )
    if result.returncode != 0:
        raise RuntimeError("ffmpeg said: " + result.stderr.strip()[-300:])
