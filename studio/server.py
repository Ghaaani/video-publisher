"""Loopback-only review studio with per-session access and a single render slot."""

from importlib.resources import files
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
import json
import re
import secrets
import webbrowser

from config import READY_DIR
from studio.render import PHOTOS, SOUNDS, VIDEOS, Settings, prepare

ASSETS = files("studio").joinpath("static")
MAX_CLIP = 2 * 1024**3
MAX_TRACK = 200 * 1024**2
OUTPUTS = {"video.mp4": "video/mp4", "caption.txt": "text/plain; charset=utf-8"}


class Studio(ThreadingHTTPServer):
    daemon_threads = False
    block_on_close = True

    def __init__(self, root=None):
        super().__init__(("127.0.0.1", 0), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.prefix = "/" + secrets.token_urlsafe(24) + "/"
        self.url = "http://" + self.host + self.prefix
        self.root = Path(root) if root is not None else READY_DIR / "studio"
        self.render_lock = Lock()
        self.created = set()

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(120)
        return connection, address


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log the session URL.

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; "
            "media-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
            "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
        )
        super().end_headers()

    def path_key(self):
        if self.headers.get("Host") != self.server.host or not self.path.startswith(
            self.server.prefix
        ):
            return None
        return self.path[len(self.server.prefix) :].split("?", 1)[0]

    def reply(self, status, data):
        encoded = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        key = self.path_key()
        if key in ("", "studio.css", "studio.js", "sample.js", "mark.svg"):
            path = ASSETS / (key or "index.html")
            mime = {
                "sample.js": "text/javascript",
                "studio.js": "text/javascript",
                "studio.css": "text/css",
                "mark.svg": "image/svg+xml",
            }.get(key, "text/html; charset=utf-8")
            content = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return
        else:
            batch, _, file = (key or "").partition("/")
            if batch not in self.server.created or file not in OUTPUTS:
                return self.send_error(404)
            path = self.server.root / batch / file
            mime = OUTPUTS[file]
            if path.is_symlink() or path.parent.is_symlink():
                return self.send_error(404)
        if not path.is_file():
            return self.send_error(404)
        size = path.stat().st_size
        start, end = 0, size - 1
        partial = self.headers.get("Range")
        if partial:
            match = re.fullmatch(r"bytes=(\d+)-(\d*)", partial)
            if not match:
                return self.send_error(416)
            start = int(match[1])
            if match[2]:
                end = min(end, int(match[2]))
            if start > end:
                return self.send_error(416)
        self.send_response(206 if partial else 200)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        if partial:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with path.open("rb") as f:
                f.seek(start)
                remaining = end - start + 1
                while remaining:
                    data = f.read(min(remaining, 256 * 1024))
                    if not data:
                        break
                    self.wfile.write(data)
                    remaining -= len(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def receive(self, target, size):
        with target.open("xb") as f:
            while size:
                block = self.rfile.read(min(size, 256 * 1024))
                if not block:
                    raise ValueError("Transfer interrupted. Select the file again.")
                f.write(block)
                size -= len(block)

    def do_POST(self):
        if (
            self.path_key() != "render"
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.headers.get("Content-Type") != "application/octet-stream"
        ):
            return self.send_error(403)
        if not self.server.render_lock.acquire(False):
            return self.reply(409, {"error": "Another export is running. Please wait."})
        try:
            total = int(self.headers.get("Content-Length", "0"))
            meta = int(self.headers.get("X-Settings-Length", "0"))
            media = int(self.headers.get("X-Media-Length", "0"))
            audio = total - meta - media
            ext = self.headers.get("X-Media-Type", "")
            track = self.headers.get("X-Track-Type", "")
            if not (
                1 <= meta <= 20000
                and 1 <= media <= MAX_CLIP
                and 0 <= audio <= MAX_TRACK
            ):
                return self.reply(
                    413,
                    {
                        "error": "Check input sizes. Maximum 2 GiB video and 200 MiB audio."
                    },
                )
            if ext not in PHOTOS | VIDEOS or (audio and track not in SOUNDS):
                return self.reply(400, {"error": "Unsupported file format."})
            settings = Settings(**json.loads(self.rfile.read(meta))).checked()
            if bool(audio) != (settings.sound == "replace"):
                raise ValueError("Check the soundtrack selection.")
            with TemporaryDirectory(prefix="video-studio-") as tmp:
                source = Path(tmp) / ("clip" + ext)
                self.receive(source, media)
                song = None
                if audio:
                    song = Path(tmp) / ("track" + track)
                    self.receive(song, audio)
                result = prepare(source, settings, song, self.server.root)
            self.server.created.add(result.name)
            self.reply(
                201,
                {
                    "id": result.name,
                    "caption": (result / "caption.txt").read_text(encoding="utf-8"),
                    "bytes": (result / "video.mp4").stat().st_size,
                },
            )
        except (TypeError, ValueError, UnicodeError):
            self.reply(
                400, {"error": "Check the file, caption, frame and audio settings."}
            )
        except (OSError, RuntimeError):
            self.reply(
                422,
                {
                    "error": "Could not export. Check FFmpeg, free space, and that the files play."
                },
            )
        finally:
            self.server.render_lock.release()


def serve(open_browser=True):
    from ffmpeg_tools import ffmpeg_binary

    ffmpeg_binary()
    with Studio() as server:
        print(
            f"Open {server.url}\nKeep this window open. Press Ctrl+C to close.",
            flush=True,
        )
        if open_browser:
            webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Closing studio. Any active export will finish first.")
