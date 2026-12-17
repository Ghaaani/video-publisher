"""Publishers: where finished videos go. The process command runs every publisher in this list."""
from config import TIKTOK_PUBLISHER
from publishers.tiktok_api import TikTokApiPublisher, is_logged_in
from publishers.tiktok_manual import TikTokManualPublisher


def choose_tiktok():
    """Pick the TikTok publisher from config.TIKTOK_PUBLISHER ("auto", "api" or "manual")."""
    if TIKTOK_PUBLISHER == "api" or (TIKTOK_PUBLISHER == "auto" and is_logged_in()):
        return TikTokApiPublisher()
    return TikTokManualPublisher()


PUBLISHERS = [
    choose_tiktok(),
    # later: YouTubePublisher(), InstagramPublisher(), ...
]
