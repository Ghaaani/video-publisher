"""
config.py - every setting in one place.

Change values here instead of hunting for them inside the other files.
All paths are built from BASE_DIR (the folder this file lives in), so the
project keeps working if you move the folder or run it from another folder.
"""
from pathlib import Path

# Path(__file__) is this file; .resolve() makes it absolute; .parent is its folder.
BASE_DIR = Path(__file__).resolve().parent

# ---- files and folders --------------------------------------------------
CSV_FILE = BASE_DIR / "pins.csv"              # the shared "database" of pins
TOKEN_FILE = BASE_DIR / "apify_token.txt"     # your Apify token, one line, never commit it
SOUND_FILE = BASE_DIR / "my_sound.mp3"        # the sound put on every video
DOWNLOAD_DIR = BASE_DIR / "pinterest_downloads"   # one folder per keyword / pin
READY_DIR = BASE_DIR / "ready_to_post"        # one sub-folder per platform

# ---- Source: Pinterest via Apify ----------------------------------------
APIFY_ACTOR = "fatihtahta~pinterest-scraper-search"
APIFY_TIMEOUT = 330    # seconds; Apify's synchronous runs stop at 300

# ---- Transformer ---------------------------------------------------------
PHOTO_SECONDS = 8      # length of the video made from a photo

# ---- Publishers ----------------------------------------------------------
TIKTOK_MAX_CAPTION = 2000   # TikTok allows about 2,200 characters; check in the app
