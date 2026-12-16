"""
publishers/tiktok_manual.py - prepares videos for a manual TikTok Studio upload.

We have no TikTok API access, so this publisher copies the video and a cleaned
caption into ready_to_post/tiktok/. You upload them at tiktok.com/tiktokstudio,
then run `python main.py posted <pin_id>` so they aren't prepared again.
When API access exists, a TikTokApiPublisher can replace this file.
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
        if status == "posted":
            return True
        # "ready" only counts if the file is really there (it may have been deleted or moved)
        return status == "ready" and (self.folder / f"{row['pin_id']}.mp4").exists()

    def publish(self, video_path, row):
        self.folder.mkdir(parents=True, exist_ok=True)
        pin_id = row["pin_id"]
        shutil.copy(video_path, self.folder / f"{pin_id}.mp4")
        caption = clean_caption(str(row.get("description", "")), TIKTOK_MAX_CAPTION)
        (self.folder / f"{pin_id}.txt").write_text(caption, encoding="utf-8")
        return "ready"
