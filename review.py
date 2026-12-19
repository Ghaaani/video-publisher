"""Generate a local review page for approved manual TikTok pairs."""

from html import escape
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


def _card(pin_id, folder):
    clip, caption = (folder / f"{pin_id}.{ext}" for ext in ("mp4", "txt"))
    problems = []
    text = ""
    for item in (clip, caption):
        try:
            if (item.is_symlink() or not item.is_file()
                    or item.resolve().parent != folder or item.stat().st_size == 0):
                problems.append(item.suffix)
            elif item == caption:
                text = item.read_text(encoding="utf-8-sig").strip()
                if not text:
                    problems.append(item.suffix)
        except (OSError, UnicodeError, RuntimeError):
            problems.append(item.suffix)
    if problems:
        content = '<p class="issue">Check ' + ' and '.join(problems) + ' before upload.</p>'
        label = "Check files"
    else:
        content = (f'<video controls preload="none" src="tiktok/{pin_id}.mp4" '
                   f'aria-label="Clip {pin_id}"></video><p dir="auto">{escape(text)}</p>')
        label = "Preview"
    return (f'<article><header><h2>Clip {pin_id}</h2><span>{label}</span></header>'
            f'{content}</article>'), bool(problems)


def write_review(rows, output: Path):
    """Only write review.html. Never change files, permissions or publishing state."""
    output.mkdir(parents=True, exist_ok=True)
    output = output.resolve()
    folder = output / "tiktok"
    if folder.is_symlink() or folder.resolve() != folder:
        raise ValueError("Use a local tiktok directory without links.")
    cards, seen = [], set()
    issues = 0
    for row in rows:
        if row.get("rights_status") != "approved" or row.get("tiktok_status") != "ready":
            continue
        pin_id = str(row.get("pin_id", ""))
        if pin_id in seen:
            continue
        if not re.fullmatch("[0-9]{1,32}", pin_id):
            issues += 1
            cards.append('<article><h2>Invalid clip ID</h2><p class="issue">Check pins.csv.</p></article>')
            continue
        seen.add(pin_id)
        card, issue = _card(pin_id, folder)
        cards.append(card)
        issues += int(issue)
    content = "".join(cards) or (
        '<article><h2>No prepared clips</h2><p>Only approved manual pairs marked ready '
        'appear here. Regenerate this page after preparing a pair.</p></article>')
    page = (HEADER + f'<div class="totals">{len(cards) - issues} available to preview'
            f' &nbsp; · &nbsp; {issues} to check</div><main>{content}</main></body></html>')
    target = output / "review.html"
    temp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output, delete=False) as f:
            temp = Path(f.name)
            f.write(page)
        temp.replace(target)
    finally:
        if temp:
            temp.unlink(missing_ok=True)
    return target


HEADER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; media-src 'self' file:; base-uri 'none'; form-action 'none'">
<title>Manual video review</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;background:#f2f5f8;color:#192e40;
margin:0 auto;max-width:1220px;padding:clamp(18px,4vw,56px)}
h1{font-size:clamp(30px,5vw,48px);margin:4px 0 8px;letter-spacing:-.045em}
h2{font-size:17px;margin:0;overflow-wrap:anywhere}strong{font-size:12px;letter-spacing:.17em;color:#087365}
p{margin:0;max-width:70ch}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:20px}
article{background:white;border:1px solid #d9e1ea;border-radius:18px;align-self:start;overflow:hidden}
header{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:18px 20px}
article p{padding:20px;white-space:pre-wrap;overflow-wrap:anywhere}
span{background:#e4f6f1;color:#065950;border-radius:30px;font-size:12px;font-weight:700;
padding:4px 12px;white-space:nowrap}video{display:block;background:#121d2b;width:100%;max-height:50vh}
.issue{background:#fff4db;color:#7c4407}.totals{margin:24px 0 16px;font-weight:600}
</style></head><body><strong>LOCAL REVIEW &nbsp; / &nbsp; TIKTOK</strong>
<h1>Prepared clips</h1>
<p>Play each clip and check its sound, caption and reuse rights. This page cannot upload
or approve anything. Regenerate it after changes to the queue.</p>"""
