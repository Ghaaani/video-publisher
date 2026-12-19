"""Exercise the local queue with synthetic IDs. No login or remote services."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import main
import storage
from publishers.tiktok_manual import TikTokManualPublisher


class QueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.csv = self.root / "pins.csv"
        self.output = io.StringIO()
        self.publisher = TikTokManualPublisher()
        self.publisher.folder = self.root / "ready"
        for context in (patch.object(storage, "CSV_FILE", self.csv),
                        patch.object(main, "PUBLISHERS", [self.publisher]),
                        redirect_stdout(self.output)):
            context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)
        storage.save_rows([
            dict(pin_id="1", keyword="other", rights_status="approved", custom="é"),
            dict(pin_id="2", keyword="test", rights_status="", description="Example"),
            dict(pin_id="3", rights_status="approved", tiktok_status="posted"),
        ])

    def test_dry_run_never_writes_or_publishes(self):
        before = self.csv.read_bytes()
        with patch.object(main, "make_video") as make, patch.object(main, "save_rows") as save:
            self.assertEqual(main.cmd_process(SimpleNamespace(dry_run=True)), 1)
            make.assert_not_called()
            save.assert_not_called()
        self.assertIn("would process 1", self.output.getvalue())
        self.assertEqual(self.csv.read_bytes(), before)

    def test_scope_cannot_override_approval_or_completed_status(self):
        with patch.object(main, "make_video") as make:
            self.assertEqual(main.cmd_process(SimpleNamespace(pin_ids=["2", "3"])), 0)
            make.assert_not_called()

    def test_guided_run_only_processes_selected_ids(self):
        args = SimpleNamespace(keyword="test", source="pinterest", limit=2, type="videos")
        with patch.object(main, "ask", side_effect=["2", "1"]), patch.object(main, "search"), \
                patch.object(main, "cmd_process", return_value=0) as process:
            main.cmd_run(args)
        process.assert_called_once_with(args, selected_ids=["2"])
        self.assertEqual(storage.load_rows()[1]["rights_status"], "approved")

    def test_failed_replacement_keeps_old_ledger(self):
        before = self.csv.read_bytes()
        with patch.object(Path, "replace", side_effect=PermissionError), self.assertRaises(SystemExit):
            storage.save_rows([{"pin_id": "99"}])
        self.assertEqual(self.csv.read_bytes(), before)
        self.assertEqual(list(self.root.glob(".pins-*.tmp")), [])

    def test_manual_output_can_repair_missing_caption(self):
        local = self.root / "final.mp4"
        local.write_bytes(b"fixture")
        with patch.object(main, "make_video", return_value=local):
            args = SimpleNamespace(pin_ids=["1"])
            self.assertEqual(main.cmd_process(args), 1)
            self.assertEqual(main.cmd_process(args), 0)
            (self.publisher.folder / "1.txt").unlink()
            self.assertEqual(main.cmd_process(args), 1)
        self.assertEqual(storage.load_rows()[0]["custom"], "é")
        self.assertTrue((self.publisher.folder / "1.txt").is_file())

    def test_manual_mode_preserves_api_progress(self):
        for status in ("posted_private", "processing", "in_drafts"):
            self.assertTrue(self.publisher.is_done({"pin_id": "1", "tiktok_status": status}))

    def test_failure_does_not_report_success(self):
        with patch.object(main, "make_video", side_effect=RuntimeError("test failure")):
            self.assertEqual(main.cmd_process(SimpleNamespace()), 0)
        self.assertEqual(storage.load_rows()[0]["last_error"], "test failure")
