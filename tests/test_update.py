"""Tests for the /harness-update safe update command and update config."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from harnesskit import __version__
from harnesskit.cli import main
from harnesskit.install import doctor, install
from harnesskit.memory import add_memory
from harnesskit.storage import HarnessError, read_json
from harnesskit.tasks import new_task, task_path
from harnesskit.update import (
    UPDATE_CONFIG, protected_snapshot, update_harness,
)

SOURCE = Path(__file__).resolve().parents[1]


class UpdateCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        new_task(self.root, "quick", "update test", "update-test", acceptance=["ok"])
        add_memory(self.root, "lesson", "update memory", "memory must survive", paths=["."])

    def run_main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), *args])
        return code, json.loads(out.getvalue())

    def test_update_command_and_config_are_installed(self):
        path = self.root / ".opencode/commands/harness-update.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("python3 .harness/run.py update", text)
        self.assertIn("protected_unchanged", text)
        self.assertIn("不要手删", text)
        report = doctor(self.root)
        self.assertEqual(len(report["update_commands"]), 1)
        self.assertTrue(report["update_commands"][0]["installed"])
        config = read_json(self.root, UPDATE_CONFIG)
        self.assertEqual(config["schema_version"], 1)
        self.assertIsNone(config["source"])

    def test_dry_run_apply_preserves_data_and_remembers_source(self):
        before = protected_snapshot(self.root)
        task_before = (self.root / task_path("update-test", "task.json")).read_bytes()
        code, preview = self.run_main("update", "--dry-run", "--source", str(SOURCE))
        self.assertEqual(code, 0)
        self.assertTrue(preview["ok"])
        self.assertTrue(preview["dry_run"])
        self.assertIsNone(preview["protected_unchanged"])
        self.assertEqual(preview["to_version"], __version__)
        self.assertFalse(read_json(self.root, UPDATE_CONFIG)["source"])

        code, result = self.run_main("update", "--source", str(SOURCE))
        self.assertEqual(code, 0)
        self.assertTrue(result["ok"])
        self.assertTrue(result["protected_unchanged"])
        self.assertEqual(protected_snapshot(self.root), before)
        self.assertEqual((self.root / task_path("update-test", "task.json")).read_bytes(), task_before)
        config = read_json(self.root, UPDATE_CONFIG)
        self.assertEqual(config["source"], str(SOURCE.resolve()))
        self.assertEqual(config["last_update"]["to_version"], __version__)

        # A source saved by a successful update is reused by /harness-update.
        code, again = self.run_main("update", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(again["source"], str(SOURCE.resolve()))

    def test_missing_source_is_an_error(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--project", str(self.root), "update", "--dry-run"])
        self.assertEqual(code, 2)
        self.assertIn("没有更新源", err.getvalue())

    def test_protected_snapshot_ignores_derived_files(self):
        before = protected_snapshot(self.root)
        (self.root / task_path("update-test", "progress.auto.json")).write_text("{}", encoding="utf-8")
        (self.root / ".harness/tasks/index.json").write_text("{}", encoding="utf-8")
        self.assertEqual(protected_snapshot(self.root), before)
        memory = self.root / ".harness/memory/index.json"
        memory.write_text(memory.read_text(encoding="utf-8") + " ", encoding="utf-8")
        self.assertNotEqual(protected_snapshot(self.root), before)

    def test_protected_change_is_reported_and_source_is_not_saved(self):
        import harnesskit.update as update_module

        def fake(source, root, *, dry_run):
            if dry_run:
                return {"kit_version": "99.0.0", "changed": []}
            (root / task_path("update-test", "task.json")).write_text("tampered", encoding="utf-8")
            return {"kit_version": "99.0.0", "changed": [".harness/tasks/update-test/task.json"],
                    "backup_id": "fake-backup"}

        with patch.object(update_module, "_run_source_upgrade", side_effect=fake):
            result = update_harness(self.root, str(SOURCE))
        self.assertFalse(result["ok"])
        self.assertFalse(result["protected_unchanged"])
        self.assertIn("backup_id", result)
        self.assertEqual(result["backup_id"], "fake-backup")
        self.assertIsNone(read_json(self.root, UPDATE_CONFIG)["source"])


if __name__ == "__main__":
    unittest.main()
