# Video Publisher

Turn a video or photo into an MP4 and a caption on your own computer. Try the **Afterglow** animation with its original music, or choose a file you have permission to use. No social account is required for the studio.

[Guide en français](docs/GUIDE_FR.md) · [Project context](CONTEXT.md) · [Checks and packaging](docs/TESTING.md) · [Queue settings](config.py)

![Video Publisher with the Afterglow sunset sample and frame, sound and caption controls](docs/studio.jpg)

## Start on Windows

1. Install Python 3.10 or newer with the `py` launcher. Extract the ZIP into a writable folder.
2. Double-click **START_STUDIO.cmd**. The first launch may download Python packages and FFmpeg. Keep the terminal open. If the browser stays closed, open the local address printed in the terminal.
3. In Chrome or Edge, choose **Load sample**. Listen to the music, review the caption and confirm the permission checkbox. Click **Export MP4 & caption**. Keep the tab visible during the 12-second sample capture.
4. Play the result with sound. Check the separate text under **Session exports**. Each run creates a new folder under `ready_to_post/studio/`. Close the studio with Ctrl+C in the terminal.

## Prepare a local file

Choose a video or photo, then select the frame and sound. The browser shows the source before export. The finished MP4 shows the actual framing and mixed-in soundtrack. Files travel over the loopback connection to a process on the same computer. The studio does not send them to a remote account.

| Choice | Result |
| --- | --- |
| 9:16, 1:1, 16:9 | 1080 × 1920, 1080 × 1080 or 1920 × 1080 at 30 fps. The whole picture fits over a soft background. |
| Original | Re-encode using the source frame, padding an odd dimension if necessary. |
| Keep, Replace, Mute | Keep the first audio track, replace it with a repeating track or remove sound. Photos last 1–60 seconds. |
| Caption | A separate UTF-8 file of up to 2,000 characters. Optional cleanup can remove credits. Review the result before posting. |

The browser accepts MP4, MOV, M4V, MKV, WebM, JPG, PNG and WebP up to 2 GiB. Replacement tracks can be MP3, WAV, M4A, AAC, OGG or FLAC up to 200 MiB. Playback support varies by browser. The final file uses H.264 video and AAC when sound is present.

The session list resets on page reload. Completed folders persist on disk. Each contains `video.mp4`, `caption.txt` and `export.json`. For a manual post, review that exact MP4 and paste its caption in the destination app. Check the account and audience there before confirming.

## Run from source

Use Python 3.10+ and FFmpeg 5.1+ with H.264 encoding. In the project directory, create and activate a virtual environment. On macOS or Linux use `python3 -m venv .venv` followed by `source .venv/bin/activate`. On Windows use `py -3 -m venv .venv` followed by `.\.venv\Scripts\Activate.ps1`.

```sh
python -m pip install -r requirements.txt
python main.py studio
```

To export from the terminal, substitute your own file paths. These commands work independently of the Pinterest queue and never submit a post.

```sh
python main.py local clip.mp4 --frame portrait --audio track.wav --caption "Evening light"
python main.py local photo.jpg --frame square --seconds 8 --mute
python main.py local clip.mov --frame source --clean --caption "A short study"
```

## Optional Pinterest queue

This part is available in the full repository. The standalone Studio package includes local editing and export only. Keep **manual** mode for file preparation. A stored login alone cannot authorize an upload.

1. Put audio you own or have permission to use in `my_sound.mp3` beside `main.py`.
2. For search, set `APIFY_TOKEN` or put your own token on one line in `apify_token.txt`. Search uses Apify credit. Check your allowance before running it.
3. Preview the selected IDs with `python main.py process --dry-run 12345` before processing.

### Prepare one pin

Run `python main.py run "green tshirt" --limit 5` for guided selection. Open the original links, check reuse rights for the visuals and sound, then enter the numbers you approve. Press Enter to stop without processing. Guided mode processes only your selection.

For separate review and processing steps, substitute a real pin ID from the list for the sample ID below.

```sh
python main.py search "green tshirt" --type videos --limit 5
python main.py list
python main.py approve 12345
python main.py process --dry-run 12345
python main.py process 12345
```

### Review before a manual upload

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
3. Replace the example callback with your own deployed URL. Run `python main.py tiktok-login` and complete consent. Paste the returned address only in the local terminal. The login saves `tiktok_token.json`.
4. Choose `api` or `auto` in the settings. The default direct mode requests `SELF_ONLY`. Set `TIKTOK_API_MODE = "inbox"` to finish in the app instead. Preview again with `python main.py process --dry-run 12345`. The console should identify the intended publisher.
5. Only when you have reviewed the exact inputs and intend to submit the named row, run `python main.py process --send-to-tiktok 12345`. An API submission requires both that explicit flag and named IDs. The guided `run` command works in manual mode. Studio exports never enter this queue automatically.

If a submission stops during transfer, inspect the saved publish ID and the destination account before retrying. Keep the website templates private until contact details, callback URL and policies are correct for the deployment.

## When a run stops

| What you see | What to check |
| --- | --- |
| No eligible pins | Check the IDs, approval column, publisher and [completion states](CONTEXT.md#publishing-states). |
| Output still uses old audio | The transformer reuses a cached `final.mp4`. Back it up and move it aside along with the manual output pair before reprocessing an unposted row. |
| Video present, caption missing | In manual mode, run `process` with that ID to restore the pair. |
| Failed upload or interrupted save | Read `last_error` and `tiktok_publish_id` in the local CSV. Check TikTok for an existing post or draft before retrying. |

## Contributing

Work on a branch, run the offline tests, open a pull request and ask another team member to review it before merging into `main`. Keep [the project context](CONTEXT.md) up to date when changing the queue or workflow.
