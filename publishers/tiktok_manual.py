"""
publishers/tiktok_manual.py - prepares videos for a manual TikTok Studio upload.

This mode copies a video and caption to ready_to_post/tiktok/. Once you
upload the pair, use the posted command to record the result.
"""
import shutil

from config import READY_DIR, TIKTOK_MAX_CAPTION
from publishers.base import Publisher, clean_caption


class TikTokManualPublisher(Publisher):
    name = "tiktok"

    def __init__(self):
        self.folder = READY_DIR / "tiktok"

    def is_done(self, row):
        status = row.get(self.status_column)
        if status in {"posted", "posted_private", "in_drafts", "processing"}:
            return True
        # Recover the pair if either the caption or the video was moved.
        return status == "ready" and all(
            (self.folder / f"{row['pin_id']}.{suffix}").is_file() for suffix in ("mp4", "txt")
        )

    def publish(self, video_path, row):
        self.folder.mkdir(parents=True, exist_ok=True)
        pin_id = row["pin_id"]
        shutil.copy(video_path, self.folder / f"{pin_id}.mp4")
        caption = clean_caption(str(row.get("description", "")), TIKTOK_MAX_CAPTION)
        (self.folder / f"{pin_id}.txt").write_text(caption, encoding="utf-8")
        return "ready"
