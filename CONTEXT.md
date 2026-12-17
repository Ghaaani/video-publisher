# Project context

Paste this file into your own Claude (or other assistant) at the start of a session,
so everyone works from the same picture. Update it when a decision changes.

## Goal

A code-only bot that:
1. **finds** videos by keyword (now: Pinterest; later: other sources),
2. **changes** them (now: replaces the audio; later: a generated voiceover, text overlays...),
3. **publishes** them (now: TikTok; later: YouTube, Instagram...).

Everyone on the team should understand what every function does and why.

## Design: Source -> Transformer -> Publisher

| part | folder | job | contract |
|---|---|---|---|
| Source | `sources/` | search by keyword, return rows | `fetch(keyword, limit, media_type) -> list[dict]` |
| Transformer | `transformers/` | turn a downloaded file into `final.mp4` | `apply(input_path, output_path, row)` |
| Publisher | `publishers/` | get `final.mp4` onto one platform | `publish(video_path, row) -> status`, `is_done(row)` |

- `pins.csv` (columns in `storage.COLUMNS`) is the shared state. **Don't rename columns without telling the team.**
- Each publisher has a status column named `<name>_status` (e.g. `tiktok_status`): empty, `ready`, or `posted`.
- Files per pin: `pinterest_downloads/<keyword>/<pin_id>/` holds `original.*`, `info.json`, `description.txt`, `final.mp4`.
- All settings live in `config.py`. Paths are relative to the project folder.

## Decisions

- **Zero spending.** Python + ffmpeg + Apify's free monthly credit. No n8n, no Google Sheets, no paid APIs.
- **Pinterest via Apify** (actor `fatihtahta~pinterest-scraper-search`), not our own scraper: Pinterest blocks direct scraping and forbids it in its terms.
- **TikTok:** two publishers. `tiktok_manual.py` prepares files in `ready_to_post/tiktok/` for TikTok Studio. `tiktok_api.py` posts through our own TikTok developer app (Content Posting API); until TikTok audits the app, posts are forced private and made public by hand. `config.TIKTOK_PUBLISHER = "auto"` uses the API once `tiktok-login` has run. The app's public pages (home, terms, privacy, OAuth callback) are in `site/`. No browser bots that click through TikTok: against its rules and a fast way to get the account restricted. No paid posting services (Upload-Post etc.): TikTok isn't on their free plans.
- **Rights gate stays.** Only `approved` rows are processed, and there is deliberately no "approve all". Captions are cleaned of the original poster's links, emails, phone numbers and @handles.
- Each person uses their **own Apify token**. Only code goes in the repo, never tokens, CSVs or media (see `.gitignore`).

## Open questions

- What should "changing the voice" become next: a generated voiceover reading the caption (free, `edge-tts`), or something else?
- The next platform after TikTok: YouTube (Data API; unverified projects may be limited to private uploads) or Instagram (needs a professional account + Meta app review)?
- A license and who owns the code, to settle before any client work.

## Suggested split of work

- Person 1: Sources (Pinterest, then others)
- Person 2: Transformers (audio, voiceover)
- Person 3: Publishers (TikTok prep, then YouTube)
- Owner: `main.py` and the `pins.csv` format (the contract)
