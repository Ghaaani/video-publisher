"""
storage.py - reading and writing pins.csv.

pins.csv is the CONTRACT between all the parts: the Source writes rows,
the Transformer and Publishers read and update them. If you rename a
column here, tell the team, because the other parts depend on it.

One row = one pin = one dict, e.g. {"pin_id": "123", "keyword": "green tshirt", ...}
"""
import csv
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from config import BASE_DIR, CSV_FILE, DOWNLOAD_DIR

COLUMNS = [
    # filled by the Source
    "pin_id", "keyword", "title", "description", "media_type", "media_url", "pin_url", "author",
    # filled by you (approve command) and by the process command
    "rights_status", "local_path", "processed_path", "tiktok_status",
    # extra details from the Source
    "creator_url", "original_link", "created_at", "reactions", "duration_sec", "thumbnail",
    # the last error the process command hit on this pin (empty when all is fine)
    "last_error",
]


def load_rows():
    """Return every row of pins.csv as a list of dicts ([] if the file doesn't exist yet)."""
    if not CSV_FILE.exists():
        return []
    # utf-8-sig skips the invisible marker Excel puts at the start of CSV files
    with open(CSV_FILE, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_rows(rows):
    """Write all rows back to pins.csv, keeping any extra columns someone added by hand."""
    fields = list(COLUMNS)
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    # A failed write must not truncate the last known approvals and publishing IDs.
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", dir=CSV_FILE.parent, prefix=".pins-", suffix=".tmp",
            newline="", encoding="utf-8", delete=False,
        ) as f:
            temporary = Path(f.name)
            writer = csv.DictWriter(f, fieldnames=fields, restval="")
            writer.writeheader()
            writer.writerows(rows)
            f.flush()
            os.fsync(f.fileno())
        temporary.replace(CSV_FILE)
    except PermissionError:
        raise SystemExit("Can't write pins.csv: close it in Excel and run the command again.")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def pin_folder(row):
    """The folder where one pin's files live: pinterest_downloads/<keyword>/<pin_id>/"""
    keyword = re.sub(r'[<>:"/\\|?*\x00-\x20]', "_", str(row.get("keyword") or "no_keyword"))
    keyword = keyword[:100].strip(". ") or "no_keyword"
    pin_id = str(row["pin_id"])
    if not re.fullmatch(r"[0-9]{1,32}", pin_id):
        raise ValueError("A numeric pin ID is required.")
    folder = DOWNLOAD_DIR / keyword / pin_id
    if not folder.resolve().is_relative_to(DOWNLOAD_DIR.resolve()):
        raise ValueError("Invalid download folder.")
    return folder


def relative(path):
    """Turn an absolute path into one relative to the project folder, for storing in the CSV."""
    try:
        return str(path.resolve().relative_to(BASE_DIR))
    except ValueError:      # the path is outside the project folder: keep it as it is
        return str(path)
