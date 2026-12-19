import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import main
from review import write_review


class ReviewTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.clips = self.root / "tiktok"
        self.clips.mkdir()
        self.row = dict(pin_id="73", rights_status="approved", tiktok_status="ready")
        self.clip = self.clips / "73.mp4"
        self.clip.write_bytes(b"test fixture")
        self.caption = self.clips / "73.txt"
        self.caption.write_text("مرحبا <script>bad()</script>", encoding="utf8")

    def render(self, *rows):
        return write_review(rows, self.root).read_text(encoding="utf8")

    def test_preview_is_local_and_escaped(self):
        page = self.render(self.row, self.row)
        self.assertIn('src="tiktok/73.mp4"', page)
        self.assertEqual(page.count("<video"), 1)
        self.assertIn("مرحبا &lt;script&gt;", page)
        self.assertNotIn("<script>", page)
        self.assertNotIn(str(self.root), page)
        self.assertEqual(self.clip.read_bytes(), b"test fixture")

    def test_only_manual_ready_and_approved(self):
        self.render(self.row)
        page = self.render(dict(self.row, rights_status=""), *(
            dict(self.row, tiktok_status=s) for s in ("processing", "in_drafts", "posted", "")))
        self.assertIn("No prepared clips", page)
        self.assertNotIn("73.mp4", page)

    def test_broken_pair_and_invalid_ids(self):
        self.caption.unlink()
        page = self.render(self.row, dict(self.row, pin_id="../73"))
        self.assertIn("2 to check", page)
        self.assertIn("Check .txt", page)
        self.assertNotIn("../73", page)
        self.assertNotIn("<video", page)

    def test_review_never_publishes_or_writes_the_queue(self):
        with patch.object(main, "READY_DIR", self.root), patch.object(main, "load_rows", return_value=[self.row]), \
                patch.object(main, "save_rows") as save, patch.object(main, "make_video") as make:
            main.cmd_review(None)
            save.assert_not_called()
            make.assert_not_called()
            self.assertTrue((self.root / "review.html").is_file())
