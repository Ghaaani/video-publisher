# Ghani Video Publisher

Turn a clip you have permission to use into a video with your own soundtrack and a caption. The Python CLI can search Pinterest through Apify, prepare files for TikTok Studio, or send them to TikTok through an authorized developer app. The queue stays on your computer.

**Before you process anything**, run `python main.py process --dry-run`. Check the publisher and the list of IDs. In the default `auto` mode, a saved TikTok token changes the next run from file preparation to API submission.

[How the queue works](CONTEXT.md) · [Settings](config.py) · [Offline tests](tests/test_queue.py)

## Set up a local copy

Use Python 3.10 or newer and FFmpeg on your PATH. From the project folder on Windows, open PowerShell and run the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ffmpeg -version
python -m unittest discover -s tests -v
python main.py process --dry-run
```

On macOS or Linux, create the environment with `python3 -m venv .venv` and activate it with `source .venv/bin/activate`. The tests use synthetic IDs and temporary files. An empty queue should report zero eligible pins.

1. Put audio you own or have permission to use in `my_sound.mp3` beside `main.py`.
2. For search, set `APIFY_TOKEN` or put your own token on one line in `apify_token.txt`. Search uses Apify credit. Check your allowance before running it.
3. For a local-only publishing step, set `TIKTOK_PUBLISHER = "manual"` in [config.py](config.py). Search and media downloads still need network access.

## Prepare one clip

Run `python main.py run "green tshirt" --limit 5` for guided selection. Open the original links, check reuse rights for the visuals and sound, then enter the numbers you approve. Press Enter to stop without processing. Guided mode processes only your selection.

For separate review and processing steps, substitute a real pin ID from the list for the sample ID below.

```sh
python main.py search "green tshirt" --type videos --limit 5
python main.py list
python main.py approve 12345
python main.py process --dry-run 12345
python main.py process 12345
```

## Review before a manual upload

In **manual** mode, run `python main.py review` and open `ready_to_post/review.html`. Play the clip with sound and compare the caption with the intended post. Read **Check files** before uploading. An empty caption may be intentional. Confirm it separately. The page only reads approved rows marked `ready`. It works offline with or without a saved API token.

Regenerate the page after changing a file or recording an upload. Keep this snapshot private and delete it when finished. It contains a copy of the captions. If playback fails in your browser, use a local player on the corresponding MP4.

In manual mode, review `ready_to_post/tiktok/12345.mp4` and `12345.txt` together. Check the caption, attribution and privacy settings before uploading in [TikTok Studio](https://www.tiktok.com/tiktokstudio). Once you have posted it, run `python main.py posted 12345`.

- Use `--type all-pins` on search to include photos.
- Both `approve` and `process` accept multiple space-separated IDs. Specifying an ID never bypasses approval.
- **Bare `process` considers every approved, unfinished row**, across keywords. Preview the entire batch with `process --dry-run` first.
- Close the CSV in Excel and use one CLI process at a time. Do not store tokens, the queue, or client media in Git.

## Optional TikTok connection

Use your own [developer app](https://developers.tiktok.com/apps) with Login Kit and Content Posting API. The client requests `user.info.basic`, `video.upload` and `video.publish`.

1. Review the website, terms, privacy and callback files under [site](site/). Host the pages you need at an HTTPS address you control. Check the registered callback URL against your actual deployment.
2. Copy [tiktok_app.example.json](tiktok_app.example.json) to `tiktok_app.json`. Enter the client key, secret and matching redirect URI locally.
3. Run `python main.py tiktok-login` and complete consent. Paste the returned address only in the local terminal. The login saves `tiktok_token.json`.
4. Choose `api` or `auto` in the settings. The default direct mode requests `SELF_ONLY`. Set `TIKTOK_API_MODE = "inbox"` to finish in the app instead. Check the dry run again, especially for files that were already prepared manually.

## When a run stops

| What you see | What to check |
| --- | --- |
| No eligible pins | Check the IDs, approval column, publisher and [completion states](CONTEXT.md#publishing-states). |
| Output still uses old audio | The transformer reuses a cached `final.mp4`. Back it up and move it aside along with the manual output pair before reprocessing an unposted row. |
| Video present, caption missing | In manual mode, run `process` with that ID to restore the pair. |
| Failed upload or interrupted save | Read `last_error` and `tiktok_publish_id` in the local CSV. Check TikTok for an existing post or draft before retrying. |

## Contributing

Work on a branch, run the offline tests, open a pull request and ask another team member to review it before merging into `main`. Keep [the project context](CONTEXT.md) up to date when changing the queue or workflow.
