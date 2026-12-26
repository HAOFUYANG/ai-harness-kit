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
        new_task(self.root, "starlink-task-quick", "update test", "update-test", acceptance=["ok"])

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
        self.assertIn("starlink-harness upgrade --dry-run --tools opencode", text)
        self.assertIn("protected_unchanged", text)
        self.assertIn("不要手删", text)
        report = doctor(self.root)
        self.assertEqual(len(report["update_commands"]), 1)
        self.assertTrue(report["update_commands"][0]["installed"])
        config = read_json(self.root, UPDATE_CONFIG)
        self.assertEqual(config["schema_version"], 1)
        self.assertIsNone(config["source"])

    def test_dry_run_apply_preserves_data_and_saves_source_when_requested(self):
        before = protected_snapshot(self.root)
        task_before = (self.root / task_path("update-test", "task.json")).read_bytes()
        code, preview = self.run_main("update", "--dry-run", "--source", str(SOURCE))
        self.assertEqual(code, 0)
        self.assertTrue(preview["ok"])
        self.assertTrue(preview["dry_run"])
        self.assertIsNone(preview["protected_unchanged"])
        self.assertEqual(preview["to_version"], __version__)
        self.assertFalse(read_json(self.root, UPDATE_CONFIG)["source"])

        code, result = self.run_main("update", "--source", str(SOURCE), "--save-source")
        self.assertEqual(code, 0)
        self.assertTrue(result["ok"])
        self.assertTrue(result["protected_unchanged"])
        self.assertEqual(protected_snapshot(self.root), before)
        self.assertEqual((self.root / task_path("update-test", "task.json")).read_bytes(), task_before)
        config = read_json(self.root, UPDATE_CONFIG)
        self.assertEqual(config["source"], str(SOURCE.resolve()))
        self.assertEqual(config["last_update"]["to_version"], __version__)
        self.assertEqual(config["last_update"]["source"], str(SOURCE.resolve()))

        # A source saved by an explicit --save-source update is reused by /harness-update.
        code, again = self.run_main("update", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(again["source"], str(SOURCE.resolve()))

    def test_update_does_not_persist_local_source_by_default(self):
        code, result = self.run_main("update", "--source", str(SOURCE))
        self.assertEqual(code, 0)
        self.assertTrue(result["ok"])
        config = read_json(self.root, UPDATE_CONFIG)
        self.assertIsNone(config["source"])
        self.assertIsNone(config["last_update"]["source"])
        raw = (self.root / UPDATE_CONFIG).read_text(encoding="utf-8")
        self.assertNotIn(str(SOURCE.resolve()), raw)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--project", str(self.root), "update", "--dry-run"])
        self.assertEqual(code, 2)
        self.assertIn("没有更新源", err.getvalue())

    def test_direct_upgrade_guards_protected_data_and_keeps_user_config(self):
        (self.root / "package.json").write_text(json.dumps({
            "name": "demo", "scripts": {"test": "node test.js", "build": "vite build"},
        }), encoding="utf-8")
        config_path = self.root / ".harness/config.json"
        config = read_json(self.root, ".harness/config.json")
        config["gates"] = []
        config["team_custom"] = {"keep": True}
        config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        task_before = (self.root / task_path("update-test", "task.json")).read_bytes()
        before = protected_snapshot(self.root)

        code, preview = self.run_main("upgrade", "--tools", "opencode", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIsNone(preview["protected_unchanged"])

        code, result = self.run_main("upgrade", "--tools", "opencode")
        self.assertEqual(code, 0)
        self.assertTrue(result["protected_unchanged"])
        self.assertEqual(protected_snapshot(self.root), before)
        self.assertEqual((self.root / task_path("update-test", "task.json")).read_bytes(), task_before)
        saved = read_json(self.root, ".harness/config.json")
        self.assertEqual(saved["gates"], [])
        self.assertEqual(saved["team_custom"], {"keep": True})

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
        project_md = self.root / ".harness/project.md"
        project_md.write_text(project_md.read_text(encoding="utf-8") + "\nmanual fact\n", encoding="utf-8")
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
