"""
main.py - the command line that connects the three parts:

    Source (sources/)  ->  Transformer (transformers/)  ->  Publishers (publishers/)
         search                     process                       process

pins.csv (storage.py) is the shared memory between the commands.

Commands:
  python main.py search "green tshirt" --type videos --limit 10
      find pins and add the new ones to pins.csv
  python main.py list
      show the pins and their status
  python main.py approve 12345 67890
      mark pins you have the right to reuse (nothing else gets processed)
  python main.py process
      approved pins: download -> transform -> prepare for every publisher
  python main.py posted 12345 67890 [--platform tiktok]
      record that you uploaded them, so they aren't prepared again
"""
import argparse
import json

from media_tools import download
from publishers import PUBLISHERS
from sources import SOURCES
from storage import load_rows, pin_folder, relative, save_rows
from transformers import TRANSFORMER


# ---------- search: Source -> pins.csv ----------
def cmd_search(args):
    source = SOURCES[args.source]
    found = source.fetch(args.keyword, args.limit, args.type)

    rows = load_rows()
    seen = {row["pin_id"] for row in rows}     # a set: fast "do we have it already?" checks
    added = 0
    for row in found:
        if row["pin_id"] in seen:
            continue
        rows.append(row)
        seen.add(row["pin_id"])
        added += 1
    save_rows(rows)
    print(f"{source.name}: {len(found)} results, {added} new pins added (total {len(rows)})")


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


def cmd_process(args):
    rows = load_rows()
    done = 0
    for row in rows:
        if str(row.get("rights_status", "")).strip().lower() != "approved":
            continue
        if all(p.is_done(row) for p in PUBLISHERS) and (pin_folder(row) / "final.mp4").exists():
            continue                       # nothing left to do for this pin

        pin_id = row["pin_id"]
        try:
            final = make_video(row)
            row["local_path"] = relative(final.parent)
            row["processed_path"] = relative(final)
            for publisher in PUBLISHERS:
                if not publisher.is_done(row):
                    row[publisher.status_column] = publisher.publish(final, row)
            row["last_error"] = ""
            done += 1
            print(f"ok   {pin_id}")
        except Exception as error:         # one bad pin must not stop the whole batch
            row["last_error"] = str(error)[:200]
            print(f"fail {pin_id}: {error}")
        save_rows(rows)                    # save after every pin so progress is never lost
    print(f"processed {done} pin(s). Files to upload are in ready_to_post/")


# ---------- the command line itself ----------
def main():
    parser = argparse.ArgumentParser(description="Find media -> change it -> prepare it for posting")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("search", help="find pins by keyword and add them to pins.csv")
    s.add_argument("keyword")
    s.add_argument("--source", choices=list(SOURCES), default="pinterest")
    s.add_argument("--type", choices=["videos", "all-pins"], default="videos")
    s.add_argument("--limit", type=int, default=10)
    s.set_defaults(func=cmd_search)

    sub.add_parser("list", help="show the pins in pins.csv").set_defaults(func=cmd_list)

    s = sub.add_parser("approve", help="mark pins you have the right to reuse")
    s.add_argument("pin_ids", nargs="+")
    s.set_defaults(func=cmd_approve)

    sub.add_parser("process", help="download, transform and prepare approved pins").set_defaults(func=cmd_process)

    s = sub.add_parser("posted", help="record that pins were uploaded to a platform")
    s.add_argument("pin_ids", nargs="+")
    s.add_argument("--platform", choices=[p.name for p in PUBLISHERS], default="tiktok")
    s.set_defaults(func=cmd_posted)

    args = parser.parse_args()
    args.func(args)     # call the function that belongs to the command you typed


if __name__ == "__main__":
    main()
