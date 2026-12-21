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

# API submissions additionally require explicit CLI confirmation and named IDs.
#   "auto"   -> the API once you've run `python main.py tiktok-login`, otherwise manual
#   "api"    -> always the API
#   "manual" -> always prepare files in ready_to_post/tiktok/ for a manual upload
TIKTOK_PUBLISHER = "manual"

# API mode:
#   "direct" -> posts the video with its caption. Until TikTok audits the app, posts are private
#               (SELF_ONLY): you make them public in the TikTok app.
#   "inbox"  -> sends the video to your TikTok inbox as a draft; you add the caption and post it in the app.
TIKTOK_API_MODE = "direct"
TIKTOK_PRIVACY = "SELF_ONLY"   # change to PUBLIC_TO_EVERYONE only after the audit is approved

TIKTOK_APP_FILE = BASE_DIR / "tiktok_app.json"      # your app's client key/secret, never commit it
TIKTOK_TOKEN_FILE = BASE_DIR / "tiktok_token.json"  # created by tiktok-login, never commit it
