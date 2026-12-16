"""Publishers: where finished videos go. The process command runs every publisher in this list."""
from publishers.tiktok_manual import TikTokManualPublisher

PUBLISHERS = [
    TikTokManualPublisher(),
    # later: YouTubePublisher(), InstagramPublisher(), ...
]
