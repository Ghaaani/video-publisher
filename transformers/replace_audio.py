"""
transformers/replace_audio.py - remove the original sound and put your own sound on it.

Videos keep their picture untouched; photos become a 9:16 video of PHOTO_SECONDS seconds.
"""
from config import PHOTO_SECONDS, SOUND_FILE
from ffmpeg_tools import run_ffmpeg
from transformers.base import Transformer


class ReplaceAudio(Transformer):
    name = "replace_audio"

    def __init__(self, sound_file=SOUND_FILE):
        self.sound_file = sound_file

    def apply(self, input_path, output_path, row):
        if not self.sound_file.exists():
            raise FileNotFoundError(f"{self.sound_file.name} not found in the project folder.")

        if str(row.get("media_type", "")).lower() == "video":
            run_ffmpeg([
                "-i", input_path,                          # input 0: the video
                "-stream_loop", "-1", "-i", self.sound_file,   # input 1: your sound, looped forever
                "-map", "0:v:0", "-map", "1:a:0",          # picture from 0, sound from 1 (old sound dropped)
                "-c:v", "copy", "-c:a", "aac",             # copy the picture as is, encode the sound
                "-shortest",                               # stop when the video ends
                "-map_metadata", "-1", "-movflags", "+faststart", output_path,
            ])
        else:
            # fit the photo inside 1080x1920 and fill the rest with black bars
            fit = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
            run_ffmpeg([
                "-loop", "1", "-i", input_path,            # repeat the photo as video frames
                "-stream_loop", "-1", "-i", self.sound_file,
                "-map", "0:v:0", "-map", "1:a:0",
                "-t", PHOTO_SECONDS, "-vf", fit,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-map_metadata", "-1", "-movflags", "+faststart", output_path,
            ])
