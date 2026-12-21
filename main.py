"""
main.py - the command line that connects the three parts:

    Source (sources/)  ->  Transformer (transformers/)  ->  Publishers (publishers/)
         search                     process                       process

pins.csv (storage.py) is the shared memory between the commands.

Commands:
  python main.py run
      the whole flow with questions: asks your keyword, searches, lets you pick pins,
      processes them and opens the folder to upload from
  python main.py search "green tshirt" --type videos --limit 10
      find pins and add the new ones to pins.csv
  python main.py list
      show the pins and their status
  python main.py approve 12345 67890
      mark pins you have the right to reuse (nothing else gets processed)
  python main.py process [--dry-run] [pin_id ...]
      approved pins: download -> transform -> prepare for every publisher
  python main.py review
      preview approved manual outputs in a local page
  python main.py posted 12345 67890 [--platform tiktok]
      record that you uploaded them, so they aren't prepared again
  python main.py tiktok-login
      sign in to TikTok once; API submissions still need explicit confirmation
"""
import argparse
import json
import os

from config import READY_DIR
from review import write_review
from media_tools import download
from publishers.registry import PUBLISHERS
from publishers.tiktok_api import TikTokApiPublisher, login as tiktok_login
from sources import SOURCES
from storage import load_rows, pin_folder, relative, save_rows
from transformers import TRANSFORMER


# ---------- search: Source -> pins.csv ----------
def search(source_name, keyword, limit, media_type):
    """Run a Source and add the new pins to pins.csv. Returns the list of new rows."""
    source = SOURCES[source_name]
    found = source.fetch(keyword, limit, media_type)

    rows = load_rows()
    seen = {row["pin_id"] for row in rows}     # a set: fast "do we have it already?" checks
    new_rows = []
    for row in found:
        if row["pin_id"] in seen:
            continue
        rows.append(row)
        seen.add(row["pin_id"])
        new_rows.append(row)
    save_rows(rows)
    print(f"{source.name}: {len(found)} results, {len(new_rows)} new pins added (total {len(rows)})")
    return new_rows


def cmd_search(args):
    search(args.source, args.keyword, args.limit, args.type)


# ---------- list / approve / posted: you editing pins.csv ----------
def cmd_list(args):
    rows = load_rows()
    if not rows:
        print("pins.csv is empty. Run the search command first.")
    for row in rows:
        label = (row.get("title") or row.get("description") or "").replace("\n", " ")[:45]
        statuses = " ".join(f"{p.name}={row.get(p.status_column) or '-'}" for p in PUBLISHERS)
        print(f"{row['pin_id']:>20} | {row.get('media_type', ''):5} | {row.get('author', '')[:16]:16} | "
              f"rights={row.get('rights_status') or '-':8} | {statuses:14} | {label}")


def cmd_review(args):
    path = write_review(load_rows(), READY_DIR)
    print(f"Open {path} locally. Queue unchanged.")


def set_column(pin_ids, column, value):
    """Set `column` to `value` on every row whose pin_id is in pin_ids. Returns how many changed."""
    rows = load_rows()
    wanted = set(pin_ids)
    changed = 0
    for row in rows:
        if row["pin_id"] in wanted:
            row[column] = value
            changed += 1
    save_rows(rows)
    missing = wanted - {row["pin_id"] for row in rows}
    if missing:
        print("not found in pins.csv:", ", ".join(sorted(missing)))
    return changed


def cmd_approve(args):
    n = set_column(args.pin_ids, "rights_status", "approved")
    print(f"approved {n} pin(s)")


def cmd_posted(args):
    publisher = next(p for p in PUBLISHERS if p.name == args.platform)
    n = set_column(args.pin_ids, publisher.status_column, "posted")
    print(f"marked {n} pin(s) as posted on {publisher.name}")


# ---------- process: download -> Transformer -> Publishers ----------
def make_video(row):
    """Download the pin and run the Transformer. Returns the path of final.mp4."""
    folder = pin_folder(row)
    final = folder / "final.mp4"
    if final.exists():           # already made on an earlier run
        return final

    folder.mkdir(parents=True, exist_ok=True)
    original = download(row["media_url"], folder / "original", str(row["media_type"]).lower())
    (folder / "info.json").write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "description.txt").write_text(str(row.get("description", "")), encoding="utf-8")

    # write to a temporary name first, so a crash never leaves a broken final.mp4 behind
    temp = folder / "final.partial.mp4"
    TRANSFORMER.apply(original, temp, row)
    temp.replace(final)
    return final


def cmd_process(args, *, selected_ids=None):
    """Process the requested subset, or the whole approved queue for bare process."""
    selected = set(selected_ids if selected_ids is not None else getattr(args, "pin_ids", ()))
    dry_run = getattr(args, "dry_run", False)
    scoped = selected_ids is not None or bool(selected)
    api = any(isinstance(p, TikTokApiPublisher) for p in PUBLISHERS)
    if api and not dry_run and (not selected or not getattr(args, "send_to_tiktok", False)):
        raise SystemExit("API upload paused. Preview with process --dry-run ID. "
                         "To send, specify the IDs and --send-to-tiktok.")
    if not api and getattr(args, "send_to_tiktok", False):
        raise SystemExit("This session is configured for manual preparation. No uploads made.")
    print("publishing with:", ", ".join(type(p).__name__ for p in PUBLISHERS))
    rows = load_rows()
    done = 0
    for row in rows:
        if scoped and row["pin_id"] not in selected:
            continue
        if str(row.get("rights_status", "")).strip().lower() != "approved":
            continue
        if all(p.is_done(row) for p in PUBLISHERS):
            continue                       # nothing left to do for this pin

        pin_id = row["pin_id"]
        if dry_run:
            print(f"would process {pin_id}")
            done += 1
            continue
        try:
            final = make_video(row)
            row["local_path"] = relative(final.parent)
            row["processed_path"] = relative(final)
            for publisher in PUBLISHERS:
                if not publisher.is_done(row):
                    if isinstance(publisher, TikTokApiPublisher):
                        status = publisher.publish(final, row, checkpoint=lambda: save_rows(rows))
                    else:
                        status = publisher.publish(final, row)
                    row[publisher.status_column] = status
            row["last_error"] = ""
            done += 1
            print(f"ok   {pin_id}")
        except Exception as error:         # one bad pin must not stop the whole batch
            row["last_error"] = str(error)[:200]
            print(f"fail {pin_id}: {error}")
        save_rows(rows)                    # save after every pin so progress is never lost
    label = "eligible" if dry_run else "processed"
    print(f"{label} {done} pin(s)")
    return done


# ---------- run: the whole flow, step by step, with questions ----------
def ask(question, default=""):
    """Ask a question in the terminal. Pressing Enter gives the default."""
    suffix = f" [{default}]" if default else ""
    answer = input(f"{question}{suffix}: ").strip()
    return answer or default


def pick_numbers(text, count):
    """Turn "1 3, 4" into [0, 2, 3] (list positions), ignoring anything that isn't a valid number."""
    picked = []
    for part in text.replace(",", " ").split():
        if part.isdigit() and 1 <= int(part) <= count and int(part) - 1 not in picked:
            picked.append(int(part) - 1)
    return picked


def open_folder(path):
    """Open a folder in the file explorer (Windows only; elsewhere just print it)."""
    print(f"Files to upload: {path}")
    if hasattr(os, "startfile"):
        os.startfile(path)


def cmd_run(args):
    if any(isinstance(p, TikTokApiPublisher) for p in PUBLISHERS):
        raise SystemExit("Use manual mode for guided runs. Use process with named IDs for API submission.")
    print("=== 1/4 Search ===")
    keyword = args.keyword or ask("Keyword to search")
    if not keyword:
        raise SystemExit("No keyword given.")
    answer = ask("How many results (keep it small, it uses Apify credit)", str(args.limit))
    limit = int(answer) if answer.isdigit() else args.limit
    search(args.source, keyword, limit, args.type)

    # every pin of this keyword that you haven't decided on yet (new ones and older ones)
    candidates = [r for r in load_rows()
                  if r.get("keyword", "").lower() == keyword.lower() and not r.get("rights_status")]
    if not candidates:
        print("No undecided pins for this keyword. Try another keyword.")
        return

    print("\n=== 2/4 Choose ===")
    print("Open the links and only pick pins you have permission to reuse.\n")
    for number, row in enumerate(candidates, start=1):
        label = (row.get("title") or row.get("description") or "").replace("\n", " ")[:60]
        print(f"{number:>3}. {row.get('author', '')[:18]:18} {row.get('duration_sec') or '':>6}s  {label}")
        print(f"     {row.get('pin_url') or row.get('original_link')}")
    chosen = pick_numbers(ask("\nNumbers to approve, e.g. 1 3 4 (Enter = none)"), len(candidates))
    if not chosen:
        print("Nothing approved. The pins stay in pins.csv; run again later to decide.")
        return
    selected_ids = [candidates[i]["pin_id"] for i in chosen]
    set_column(selected_ids, "rights_status", "approved")

    print("\n=== 3/4 Process ===")
    if not cmd_process(args, selected_ids=selected_ids):
        print("No new output. Review the status and last_error columns in pins.csv.")
        return

    print("\n=== 4/4 Review ===")
    snapshot = write_review(load_rows(), READY_DIR)
    print("Check the prepared files and captions:", snapshot)
    print("Upload each .mp4 at https://www.tiktok.com/tiktokstudio and paste the caption from its .txt file.")
    print("Then run:  python main.py posted <pin_id> ...")
    open_folder(READY_DIR / "tiktok")


# ---------- tiktok-login: one-time sign-in for the API publisher ----------
def cmd_tiktok_login(args):
    tiktok_login()


# ---------- the command line itself ----------
def main():
    parser = argparse.ArgumentParser(description="Find media -> change it -> prepare it for posting")
    sub = parser.add_subparsers(dest="command", required=True)

    from studio.commands import register
    register(sub)
    s = sub.add_parser("run", help="the whole flow with questions: search -> choose -> process -> upload")
    s.add_argument("keyword", nargs="?", help="optional; you'll be asked if you leave it out")
    s.add_argument("--source", choices=list(SOURCES), default="pinterest")
    s.add_argument("--type", choices=["videos", "all-pins"], default="videos")
    s.add_argument("--limit", type=int, default=10)
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("search", help="find pins by keyword and add them to pins.csv")
    s.add_argument("keyword")
    s.add_argument("--source", choices=list(SOURCES), default="pinterest")
    s.add_argument("--type", choices=["videos", "all-pins"], default="videos")
    s.add_argument("--limit", type=int, default=10)
    s.set_defaults(func=cmd_search)

    sub.add_parser("list", help="show the pins in pins.csv").set_defaults(func=cmd_list)

    sub.add_parser("review", help="build a local preview of prepared manual clips").set_defaults(func=cmd_review)

    s = sub.add_parser("approve", help="mark pins you have the right to reuse")
    s.add_argument("pin_ids", nargs="+")
    s.set_defaults(func=cmd_approve)

    s = sub.add_parser("process", help="process approved pins, optionally limited to specific IDs")
    s.add_argument("pin_ids", nargs="*", help="only consider these pin IDs")
    s.add_argument("--dry-run", action="store_true", help="list eligible IDs without changing anything")
    s.add_argument("--send-to-tiktok", action="store_true",
                   help="allow API submission of the named IDs when API mode is configured")
    s.set_defaults(func=cmd_process)

    s = sub.add_parser("posted", help="record that pins were uploaded to a platform")
    s.add_argument("pin_ids", nargs="+")
    s.add_argument("--platform", choices=[p.name for p in PUBLISHERS], default="tiktok")
    s.set_defaults(func=cmd_posted)

    sub.add_parser("tiktok-login", help="sign in to TikTok once, so process can post through the API"
                   ).set_defaults(func=cmd_tiktok_login)

    args = parser.parse_args()
    args.func(args)     # call the function that belongs to the command you typed


if __name__ == "__main__":
    main()
