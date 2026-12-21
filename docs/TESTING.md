# Checks and packaging

## Local checks

From the repository root with the dependencies installed, run these commands.

```sh
python -m unittest discover -s tests -v
node --check studio/static/sample.js
node --check studio/static/studio.js
```

FFmpeg and FFprobe on PATH enable the four real-media tests. Without them those tests are skipped. Node is used only for syntax checking. Tests use synthetic files in temporary directories and fake responses for posting. They require no account, API credit, credentials or user video.

| Area | Expected behavior |
| --- | --- |
| Queue | Approval, specific IDs, dry runs, restoration of incomplete manual pairs and file replacement on failure |
| Local review | HTML-escaped captions, no unapproved or completed rows and warnings for missing files |
| Studio | Same-origin requests, session-scoped reads, byte-range playback, unique folders and failure cleanup |
| Media | Portrait with looping replacement sound, square without sound, source dimensions with audio and a landscape photo |
| Optional API | Named IDs and an explicit send flag are required. An interrupted upload retains its provider ID and is skipped on rerun. |

## Studio package

Run `python tools/package_studio.py` to build `dist/VideoPublisher_Studio.zip`. It includes a Windows launcher, a Python zip application, a screenshot and the French guide. The build uses an explicit file list. Personal files, the account integrations and the search queue stay outside the package.

Extract to a writable directory. With Python 3.10+ and FFmpeg installed, run `python VideoPublisher.pyz --no-browser` and visit the local address printed in the terminal. On Windows, the CMD launcher can install an FFmpeg wheel on first use. The kit requires Python.

## Acceptance run

1. Open a fresh session. Choose **Load sample** and review the original motion graphic and track. Export it and play the result. A browser recording can vary slightly in length with device speed.
2. Drop a second, local video. Verify the rights confirmation resets. Choose square and mute. Enter a caption with a fictional email address and enable cleanup. Check that the second export has no sound or email, and that the original folder remains.
3. Try the review links, download a copy of the caption, then refresh. The session list clears. Both folders should still be on disk.
4. Close the application. Check the terminal for errors. No external traffic is necessary during local editing or export.

A successful offline run does not verify real Apify results, a live TikTok account, the app’s provider permissions or public visibility. Test any changes to those integrations separately with explicit authorization.
