"""Studio CLI entry points. None of these commands can submit a post."""

from pathlib import Path

from config import PHOTO_SECONDS
from studio.render import FORMATS, Settings, prepare


def cmd_local(args):
    settings = Settings(
        args.frame,
        "replace" if args.audio else "mute" if args.mute else "original",
        args.caption,
        args.seconds,
        args.clean,
    )
    try:
        print(prepare(args.file, settings, args.audio))
    except (OSError, RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from error


def cmd_studio(args):
    from studio.server import serve

    serve(open_browser=not args.no_browser)


def register(sub):
    studio = sub.add_parser("studio", help="open the local video workspace")
    studio.add_argument("--no-browser", action="store_true")
    studio.set_defaults(func=cmd_studio)
    local = sub.add_parser(
        "local", help="prepare one local video or photo without posting"
    )
    local.add_argument("file", type=Path)
    local.add_argument("--frame", choices=[*FORMATS, "source"], default="portrait")
    local.add_argument("--caption", default="")
    local.add_argument(
        "--clean", action="store_true", help="remove common contact patterns"
    )
    sound = local.add_mutually_exclusive_group()
    sound.add_argument("--audio", type=Path)
    sound.add_argument("--mute", action="store_true")
    local.add_argument(
        "--seconds", type=int, default=PHOTO_SECONDS, help="photo duration"
    )
    local.set_defaults(func=cmd_local)
