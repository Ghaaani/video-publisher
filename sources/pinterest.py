"""
sources/pinterest.py - Pinterest search through the Apify scraper.

Apify runs the scraper on its servers and sends back the results as JSON.
This file sends the search, then converts each result into one CSV row.
"""
import os

import requests

from config import APIFY_ACTOR, APIFY_TIMEOUT, TOKEN_FILE
from storage import COLUMNS
from sources.base import Source


def get_token():
    """Read the Apify token from the APIFY_TOKEN environment variable or from apify_token.txt."""
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token and TOKEN_FILE.exists():
        token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    if not token:
        raise SystemExit("No Apify token. Put it in apify_token.txt or set APIFY_TOKEN.")
    return token


def item_to_row(item):
    """Turn one Apify result (a big nested dict) into one flat row for pins.csv."""
    # `x.get("key") or {}` gives an empty dict instead of None, so the next .get() can't crash
    pin = item.get("pin") or {}
    media = item.get("media") or {}
    video = media.get("video") or {}
    images = media.get("images") or {}
    creator = item.get("creator") or {}
    is_video = item.get("type") == "video"

    if is_video:
        media_url = video.get("hls_url")
    else:
        media_url = (images.get("original") or {}).get("url")
    duration_ms = video.get("duration")

    row = {column: "" for column in COLUMNS}   # start with every column empty
    row.update({
        "pin_id": str(item.get("id", "")),
        "keyword": item.get("seed_value", ""),
        # `a or b or c` keeps the first value that isn't empty
        "title": pin.get("title") or item.get("title") or pin.get("alt_text") or "",
        "description": pin.get("description") or "",
        "media_type": "video" if is_video else "photo",
        "media_url": media_url or "",
        "pin_url": item.get("url", ""),
        "author": creator.get("username", ""),
        "creator_url": creator.get("url", ""),
        "original_link": pin.get("link") or "",
        "created_at": pin.get("created_at") or "",
        "reactions": (pin.get("reaction_counts") or {}).get("1", ""),
        "duration_sec": duration_ms / 1000 if duration_ms else "",
        "thumbnail": video.get("thumbnail") or (images.get("medium") or {}).get("url", ""),
    })
    return row


class PinterestSource(Source):
    name = "pinterest"

    def fetch(self, keyword, limit, media_type):
        response = requests.post(
            f"https://api.apify.com/v2/acts/{APIFY_ACTOR}/run-sync-get-dataset-items",
            headers={"Authorization": f"Bearer {get_token()}"},
            json={"queries": [keyword], "type": media_type, "limit": limit},
            timeout=APIFY_TIMEOUT,
        )
        if response.status_code == 401:
            raise SystemExit("Apify rejected the token (401). Check apify_token.txt.")
        if response.status_code == 408:
            raise SystemExit("The run took too long for a synchronous call. Lower --limit and try again.")
        response.raise_for_status()

        rows = []
        for item in response.json():
            if item.get("type") not in ("pin", "video"):   # skip boards, ads, etc.
                continue
            row = item_to_row(item)
            if row["media_url"]:
                rows.append(row)
        return rows
