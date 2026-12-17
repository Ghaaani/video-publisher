# pinterest-test

Finds videos by keyword, changes them (for now: replaces the sound), and prepares them for posting.

```
Source (Pinterest)  ->  Transformer (replace audio)  ->  Publisher (TikTok, manual upload)
```

Everything is free: Python, ffmpeg, and Apify's free monthly credit for the Pinterest search.

## Setup (once)

1. Install **Python 3.10+** and **ffmpeg**. Both commands must work in a terminal:
   ```
   python --version
   ffmpeg -version
   ```
   On Windows: `winget install Gyan.FFmpeg`, then open a new terminal.
2. Install the Python library:
   ```
   pip install -r requirements.txt
   ```
3. In the project folder, create **`apify_token.txt`** with your own Apify token on one line
   (Apify > Settings > API & integrations). Each person uses their own token. Never commit it or paste it in a chat.
4. Put the sound you want on every video in the project folder as **`my_sound.mp3`**.

## Daily use

The easy way: one guided command that asks your keyword, searches, lets you pick the pins
you have the right to reuse, processes them and opens the folder to upload from:

```
python main.py run
```

Or step by step:

```
python main.py search "green tshirt" --type videos --limit 10
python main.py list
python main.py approve 728386939771277524 206039751698666525
python main.py process
python main.py posted 728386939771277524
```

| command | what it does |
|---|---|
| `search` | runs the Pinterest scraper on Apify and adds new pins to `pins.csv` (keep `--limit` small: it uses your Apify credit) |
| `list` | shows each pin with its rights and platform status |
| `approve` | marks pins you have the right to reuse. Only approved pins are processed |
| `process` | downloads each approved pin, replaces the sound, and puts `<pin_id>.mp4` + `<pin_id>.txt` (cleaned caption) in `ready_to_post/tiktok/` |
| `posted` | after you upload in [TikTok Studio](https://www.tiktok.com/tiktokstudio), records it so the pin isn't prepared again |

Close `pins.csv` in Excel before running a command: Excel locks the file.

## Posting to TikTok automatically (optional)

By default, `process` prepares files for a manual upload. To post through TikTok's official API instead:

1. Create your own app at [developers.tiktok.com](https://developers.tiktok.com/apps) with **Login Kit** and
   **Content Posting API** (scopes `user.info.basic`, `video.upload`, `video.publish`).
   The website, terms, privacy and callback pages it asks for are in `site/` (hosted on GitHub Pages).
2. Copy `tiktok_app.example.json` to `tiktok_app.json` and fill in your Client key and Client secret.
   Never commit it.
3. Sign in once: `python main.py tiktok-login`
4. From then on, `process` and `run` post through the API.

Until TikTok audits the app, API posts are **private** (only you see them): open the TikTok app and
make them public there. Settings are in `config.py` (`TIKTOK_PUBLISHER`, `TIKTOK_API_MODE`, `TIKTOK_PRIVACY`).

## Project layout

```
main.py              command line: connects the parts
config.py            all settings (paths, actor name, caption length...)
storage.py           reads/writes pins.csv - the contract between the parts
media_tools.py       ffmpeg + download helpers
sources/             where media comes from      (base.py + pinterest.py)
transformers/        how media is changed        (base.py + replace_audio.py)
publishers/          where finished videos go    (base.py + tiktok_manual.py)
```

To add a new part, copy the pattern: a new file with a class that inherits from the folder's `base.py`,
then register it in that folder's `__init__.py`. See `CONTEXT.md` for the goals and decisions.

## Rules

- Content: only approve pins you have permission to reuse, or free-to-reuse sources (Pexels, Pixabay).
- Git: no commits straight to `main`. Make a branch, open a pull request, and have one other person review it.
