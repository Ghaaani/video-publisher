"""Render a local, reviewable MP4 and caption without opening a network connection."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import secrets

from config import PHOTO_SECONDS, READY_DIR, TIKTOK_MAX_CAPTION
from ffmpeg_tools import run_ffmpeg
from publishers.base import clean_caption

FORMATS = {"portrait": (1080, 1920), "square": (1080, 1080), "landscape": (1920, 1080)}
PHOTOS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEOS = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
SOUNDS = {".mp3", ".m4a", ".wav", ".ogg", ".aac", ".flac"}


@dataclass(frozen=True)
class Settings:
    layout: str = "portrait"
    sound: str = "original"
    caption: str = ""
    photo_seconds: int = PHOTO_SECONDS
    clean: bool = False

    def checked(self):
        if self.layout not in (*FORMATS, "source"):
            raise ValueError("Choose a supported frame.")
        if self.sound not in ("original", "mute", "replace"):
            raise ValueError("Choose an audio mode.")
        if type(self.photo_seconds) is not int or not 1 <= self.photo_seconds <= 60:
            raise ValueError("Photo duration must be between 1 and 60 seconds.")
        if not isinstance(self.caption, str) or len(self.caption) > TIKTOK_MAX_CAPTION:
            raise ValueError(f"Limit the caption to {TIKTOK_MAX_CAPTION} characters.")
        if type(self.clean) is not bool:
            raise ValueError("Invalid caption setting.")
        return self


def filters(layout):
    if layout == "source":
        return ["-map", "0:v:0", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2"]
    w, h = FORMATS[layout]
    # Square pixels before the split preserve the proportions of anamorphic sources.
    graph = (
        "[0:v:0]scale=trunc(iw*sar/2)*2:ih,setsar=1,split=2[base][front];"
        f"[base]scale={w // 4}:{h // 4}:force_original_aspect_ratio=increase,"
        f"crop={w // 4}:{h // 4},gblur=sigma=18,eq=brightness=-0.18,scale={w}:{h},setsar=1[bg];"
        f"[front]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        "setsar=1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1[out]"
    )
    return ["-filter_complex", graph, "-map", "[out]"]


def render(source, target, settings, audio=None):
    """Render only the selected picture and sound. Never pass URLs to this renderer."""
    settings.checked()
    source = Path(source).resolve(strict=True)
    ext = source.suffix.lower()
    if ext not in PHOTOS | VIDEOS or not source.is_file():
        raise ValueError("Select a supported video or photo.")
    photo = ext in PHOTOS
    inputs = ["-loop", "1", "-framerate", "30"] if photo else []
    inputs += ["-protocol_whitelist", "file,pipe", "-i", source]
    if settings.sound == "replace":
        if (
            not audio
            or Path(audio).suffix.lower() not in SOUNDS
            or not Path(audio).is_file()
        ):
            raise ValueError("Choose a soundtrack to replace the audio.")
        inputs += [
            "-stream_loop",
            "-1",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            Path(audio).resolve(),
        ]
        mapping = ["-map", "1:a:0"]
    elif settings.sound == "original" and not photo:
        mapping = ["-map", "0:a:0?"]
    else:
        mapping = ["-an"]
    duration = ["-t", settings.photo_seconds] if photo else []
    if settings.sound == "replace" and not photo:
        duration = ["-shortest"]
    timing = [] if settings.layout == "source" else ["-r", "30", "-fps_mode", "cfr"]
    run_ffmpeg(
        inputs
        + filters(settings.layout)
        + mapping
        + duration
        + timing
        + [
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-sn",
            "-dn",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            target,
        ]
    )


def prepare(source, settings, audio=None, root=None):
    """Publish a completed local folder atomically, even if the same source is used twice."""
    settings.checked()
    root = Path(root) if root is not None else READY_DIR / "studio"
    root.mkdir(parents=True, exist_ok=True)
    label = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(5)
    output = root / label
    caption = settings.caption.strip()
    if settings.clean:
        caption = clean_caption(caption, TIKTOK_MAX_CAPTION)
    with TemporaryDirectory(prefix=".render-", dir=root) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        render(source, stage / "video.mp4", settings, audio)
        if not (stage / "video.mp4").stat().st_size:
            raise RuntimeError("No video was produced.")
        (stage / "caption.txt").write_text(caption, encoding="utf-8")
        info = {
            "frame": settings.layout,
            "sound": settings.sound,
            "cleaned": settings.clean,
            "bytes": (stage / "video.mp4").stat().st_size,
            "status": "local",
        }
        (stage / "export.json").write_text(
            json.dumps(info, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(output)
    return output
