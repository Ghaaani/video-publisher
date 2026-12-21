# Project context

The goal is a small, local video workflow the team can understand and maintain. Operators choose what they have permission to reuse. Each operator keeps separate credentials and media. Keep costs low and predictable by limiting searches, using local FFmpeg and avoiding scheduled or paid publishing by default.

## A local export and a social submission are separate decisions

The desktop studio works with files already on the operator’s computer. The browser sends a chosen file and optional audio to a temporary session on 127.0.0.1. Only one render can run at a time. Each completed folder is moved into place after all three outputs are written. The browser can retrieve only exports created in its current server session. Temporary input copies are removed at the end of the request. Keep the session address and output folders private.

The studio never reads the Pinterest queue or requests a TikTok login. The command-line queue remains available for team workflows. Manual preparation is the default. API processing is restricted to named IDs with an explicit send flag, even when an operator has already signed in. A dry run does not download, render or submit a clip.

## What owns each decision

| Component | Responsibility | Extension point |
| --- | --- | --- |
| [Studio](studio/server.py) | Serve the local UI, receive selected files, and limit playback to this session | Add fixed routes and test them with temporary files |
| [Local renderer](studio/render.py) | Frame, soundtrack, optional caption cleanup and atomic export | Add a preset to the renderer and browser together |
| [main.py](main.py) | Search, selection, approval and retry decisions | Command arguments and per-row orchestration |
| [sources](sources/) | Map search results into rows, currently via the Apify actor configured in [config.py](config.py) | Implement `fetch(keyword, limit, media_type)` and register in `sources/__init__.py` |
| [storage.py](storage.py) | Keep the CSV schema, additional columns and relative paths | Coordinate field changes with every consumer |
| [media_tools.py](media_tools.py) | Local files, HTTP media and HLS downloads | Pass FFmpeg arguments as a list |
| [transformers](transformers/) | Replace audio on a video or fit a photo into a portrait frame | Implement `apply(input_path, output_path, row)` and select the transformer |
| [publishers](publishers/) | Prepare files or submit an upload | Implement `is_done(row)` and `publish(video_path, row)`, then register the publisher |

## From search to output

1. Search adds new rows by string `pin_id`. Repeated search leaves previous decisions in place. Preserve IDs as text when opening the CSV in a spreadsheet.
2. Only `rights_status=approved` can enter processing. Keep approval explicit per item. Guided selection uses the selected IDs, while an unscoped batch considers the entire queue.
3. Each work folder under `pinterest_downloads/<keyword>/<pin_id>/` holds the original file, metadata, description and rendered clip. A successful transform replaces the partial file with `final.mp4`.
4. Each publisher decides whether it still needs that clip. Manual mode copies the MP4 and writes a cleaned caption. Review the text yourself, including any credit required by the source.
5. After each attempted row, the CLI writes a temporary CSV beside the original, flushes it and replaces the old file. This reduces the risk of a truncated queue during write failures. Concurrent commands can still overwrite each other's changes. Remote uploads and local CSV updates cannot be committed together.

## Publishing states

| `tiktok_status` | Meaning | What happens next |
| --- | --- | --- |
| Empty | No recorded output | Check approval and any prior error. |
| `ready` | Manual preparation completed | A missing file triggers repair in manual mode. API mode still requires an explicit ID and send flag. |
| `processing` | A publish ID was issued and no final result has been recorded | Both modes skip it. Check the app and the stored publish ID. |
| `in_drafts` | The video reached the inbox | Finish in TikTok. |
| `posted_private` | API submission completed privately | Review visibility in the app. |
| `posted` | An API result or a manual confirmation recorded completion | Both modes skip it, even if the local video was moved. |

Always reconcile an uncertain upload before retrying. The queue saves the publish ID and processing state before transmitting the media. An interrupted transfer stays blocked until someone checks the provider’s result. Never put raw tokens, logs, callback addresses with authorization codes, or real queue rows in a pull request.

## Open decisions

Voiceover, overlays and support for YouTube or Instagram remain future options. Before adding a second source, define how to avoid overlapping IDs. Before distributing the software for client use, settle code ownership and licensing with the team. The [offline queue tests](tests/test_queue.py) are the starting point for changes to approval, storage or retry behavior.

## Two checks before a manual upload

The dry run answers “what would processing do?” and reads the selected publisher. The local review answers “what did we prepare?” and checks files already written by the manual publisher. It never runs processing or makes a posting decision. Generate a fresh snapshot with `python main.py review` after any queue change.

| Queue state | Local review |
| --- | --- |
| Approved, ready and both files present | A video with native playback controls and the current text caption |
| Approved and ready, incomplete pair or blank caption | A check-files notice. Review the local originals before processing again. |
| Unapproved, processing, in drafts or posted | Omitted from the manual queue |
| Invalid ID on a ready row | A warning without using the ID as a path |

The page is local HTML with relative links. It does not validate codecs, copyright, consent, audio content or the accuracy of captions. It copies captions into the snapshot and links to the clips on disk. A new review replaces the old snapshot. The CSV and media stay intact.

[VidPipe](https://github.com/htekdev/vidpipe) and [PostClerk](https://github.com/superclerkhq/postclerk) were useful examples of separating preparation from a review decision. This implementation keeps the existing CSV contract and adds no login, scheduler or server.
