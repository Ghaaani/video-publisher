"""Offline end-to-end checks for the local renderer, studio and publishing gate."""

import json
from contextlib import redirect_stdout
from http.client import HTTPConnection
from io import StringIO
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import main
import storage
from ffmpeg_tools import run_ffmpeg
from publishers import tiktok_api
from publishers.tiktok_api import TikTokApiPublisher
from studio.render import Settings, prepare
from studio.server import Studio


class LocalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_invalid_settings(self):
        for invalid in [
            dict(layout="bad"),
            dict(sound="upload"),
            dict(photo_seconds=0),
            dict(photo_seconds=True),
            dict(caption="a" * 2001),
            dict(clean="yes"),
        ]:
            with self.subTest(invalid=list(invalid)), self.assertRaises(ValueError):
                Settings(**invalid).checked()

    def test_failed_export_does_not_leave_partial_file(self):
        with patch("studio.render.render", side_effect=RuntimeError("encode failed")):
            with self.assertRaises(RuntimeError):
                prepare("clip.mp4", Settings(), root=self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_output_is_unique_and_caption_is_opt_in(self):
        def fake(src, output, *args):
            output.write_bytes(b"output")

        with patch("studio.render.render", side_effect=fake):
            caption = "Soleil مرحبا @credit https://example.org"
            a = prepare("x.mp4", Settings(caption=caption), root=self.root)
            b = prepare("x.mp4", Settings(caption=caption, clean=True), root=self.root)
        self.assertNotEqual(a, b)
        self.assertEqual((a / "caption.txt").read_text(encoding="utf8"), caption)
        self.assertEqual((b / "caption.txt").read_text(encoding="utf8"), "Soleil مرحبا")
        self.assertEqual(json.loads((b / "export.json").read_text())["status"], "local")

    def test_constrain_work_folder(self):
        with patch.object(storage, "DOWNLOAD_DIR", self.root):
            p = storage.pin_folder(dict(keyword="../../outside", pin_id="123"))
            self.assertTrue(p.resolve().is_relative_to(self.root))
            with self.assertRaises(ValueError):
                storage.pin_folder(dict(pin_id="../123"))

    def test_api_upload_requires_ids_and_explicit_flag(self):
        with (
            patch.object(main, "PUBLISHERS", [TikTokApiPublisher()]),
            patch.object(main, "make_video") as make,
        ):
            with self.assertRaises(SystemExit):
                main.cmd_process(SimpleNamespace(pin_ids=["7"]))
            with self.assertRaises(SystemExit):
                main.cmd_process(SimpleNamespace(pin_ids=[], send_to_tiktok=True))
            with self.assertRaises(SystemExit):
                main.cmd_run(SimpleNamespace())
            make.assert_not_called()

    def test_uncertain_upload_is_checkpointed_and_skipped(self):
        row = dict(pin_id="1", rights_status="approved")
        csv = self.root / "pins.csv"
        clip = self.root / "clip.mp4"
        clip.write_bytes(b"sample")

        def dropped(*args):
            self.assertEqual(storage.load_rows()[0]["tiktok_status"], "processing")
            raise RuntimeError("upload interrupted")

        with (
            patch.object(storage, "CSV_FILE", csv),
            patch.object(main, "PUBLISHERS", [TikTokApiPublisher()]),
            patch.object(main, "make_video", return_value=clip),
            patch.object(tiktok_api, "TIKTOK_API_MODE", "inbox"),
            patch.object(tiktok_api, "get_access_token", return_value="mock"),
            patch.object(
                tiktok_api,
                "api_post",
                return_value={"data": {"publish_id": "sample", "upload_url": "unused"}},
            ),
            patch.object(tiktok_api, "upload_file", side_effect=dropped) as upload,
            redirect_stdout(StringIO()),
        ):
            storage.save_rows([row])
            args = SimpleNamespace(pin_ids=["1"], send_to_tiktok=True)
            self.assertEqual(main.cmd_process(args), 0)
            self.assertEqual(main.cmd_process(args), 0)
            self.assertEqual(upload.call_count, 1)
            saved = storage.load_rows()[0]
            self.assertEqual(saved["tiktok_publish_id"], "sample")
            self.assertEqual(saved["last_error"], "upload interrupted")


class ServerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.server = Studio(Path(folder.name))
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()

    def request(self, path, method="GET", data=None, headers=None):
        conn = HTTPConnection(self.server.host, timeout=5)
        try:
            conn.request(method, path, body=data, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_only_current_session_assets_are_served(self):
        self.assertEqual(self.request("/")[0], 404)
        self.assertEqual(self.request(self.server.prefix)[0], 200)
        self.assertEqual(self.request(self.server.prefix + "../pins.csv")[0], 404)
        self.assertEqual(
            self.request(self.server.prefix, headers={"Host": "example.org"})[0], 404
        )

    def test_requires_same_origin(self):
        self.assertEqual(
            self.request(
                self.server.prefix + "render",
                "POST",
                b"bad",
                {
                    "Origin": "https://example.org",
                    "Content-Type": "application/octet-stream",
                },
            )[0],
            403,
        )

    def test_render_and_byte_ranges(self):
        def fake(src, target, *args):
            target.write_bytes(src.read_bytes())

        body = b'{"caption":"Hello"}'
        headers = {
            "Origin": "http://" + self.server.host,
            "Content-Type": "application/octet-stream",
            "X-Settings-Length": str(len(body)),
            "X-Media-Length": "5",
            "X-Media-Type": ".mp4",
        }
        with patch("studio.render.render", side_effect=fake):
            status, data = self.request(
                self.server.prefix + "render", "POST", body + b"video", headers
            )
        self.assertEqual(status, 201)
        url = self.server.prefix + json.loads(data)["id"] + "/"
        self.assertEqual(
            self.request(url + "video.mp4", headers={"Range": "bytes=1-3"}),
            (206, b"ide"),
        )
        self.assertEqual(
            self.request(url + "video.mp4", headers={"Range": "bytes=8-"})[0], 416
        )
        self.assertEqual(self.request(url + "caption.txt"), (200, b"Hello"))
        self.assertEqual(self.request(url + "export.json")[0], 404)


@unittest.skipUnless(
    shutil.which("ffprobe") and shutil.which("ffmpeg"), "needs ffmpeg and ffprobe"
)
class MediaTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "input.mp4"
        self.audio = self.root / "music.wav"
        run_ffmpeg(
            [
                "-f",
                "lavfi",
                "-i",
                "color=blue:s=160x90:d=1",
                "-f",
                "lavfi",
                "-i",
                "sine=d=1",
                "-metadata",
                "title=Fixture",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                self.source,
            ]
        )
        run_ffmpeg(
            ["-f", "lavfi", "-i", "sine=frequency=330:duration=0.25", self.audio]
        )

    def probe(self, output):
        result = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_format",
                    "-show_streams",
                    "-of",
                    "json",
                    output / "video.mp4",
                ]
            )
        )
        self.assertNotIn("title", result["format"].get("tags", {}))
        return result["streams"]

    def test_portrait_with_looped_short_track(self):
        video, audio = self.probe(
            prepare(self.source, Settings(sound="replace"), self.audio, self.root)
        )
        self.assertEqual(
            (video["width"], video["height"], video["codec_name"]), (1080, 1920, "h264")
        )
        self.assertEqual(audio["codec_name"], "aac")
        self.assertAlmostEqual(float(audio["duration"]), 1, delta=0.12)

    def test_square_without_audio(self):
        (video,) = self.probe(
            prepare(
                self.source, Settings(layout="square", sound="mute"), root=self.root
            )
        )
        self.assertEqual((video["width"], video["height"]), (1080, 1080))

    def test_source_frame_and_audio(self):
        video, audio = self.probe(
            prepare(self.source, Settings(layout="source"), root=self.root)
        )
        self.assertEqual((video["width"], video["height"]), (160, 90))
        self.assertEqual(audio["codec_name"], "aac")

    def test_landscape_photo_fills_duration_with_short_audio(self):
        photo = self.root / "still.jpg"
        run_ffmpeg(["-i", self.source, "-frames:v", "1", photo])
        options = Settings(layout="landscape", sound="replace", photo_seconds=1)
        video, audio = self.probe(prepare(photo, options, self.audio, self.root))
        self.assertEqual((video["width"], video["height"]), (1920, 1080))
        for stream in [video, audio]:
            self.assertAlmostEqual(float(stream["duration"]), 1, delta=0.10)
