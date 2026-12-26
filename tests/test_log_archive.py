"""Tests for run-log retention / archive and events rotation."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from harnesskit.cli import main
from harnesskit.install import install
from harnesskit.logs import archive_logs, show_logs, summarize_logs, retention_settings
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import check, load_task, new_task, task_path


def set_retention(root, **values):
    cfg = read_json(root, ".harness/config.json")
    cfg.setdefault("logging", {}).setdefault("retention", {}).update(values)
    atomic(root, ".harness/config.json", encoded(cfg))


class LogArchiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        cfg.setdefault("logging", {}).setdefault("retention", {}).update({
            "enabled": False, "keep_latest_runs": 1, "archive_after_days": 999,
            "max_runs_per_task": 100, "max_total_mb": 200, "max_events_mb": 5,
        })
        atomic(self.root, ".harness/config.json", encoded(cfg))
        new_task(self.root, "starlink-task-quick", "archive task", "archive", acceptance=["ok"])
        self.run_ids = [check(self.root, "archive")["id"] for _ in range(4)]

    def run_dir(self, run_id):
        return self.root / task_path("archive", f"runs/{run_id}")

    def all_archived(self):
        return all((self.run_dir(run_id) / "archived.json").exists() for run_id in self.run_ids)

    def test_dry_run_then_archive_protects_latest_and_keeps_check(self):
        set_retention(self.root, archive_after_days=0)
        old_task = load_task(self.root, "archive")
        last_check = old_task["last_check"]

        preview = archive_logs(self.root, dry_run=True)
        self.assertTrue(preview["dry_run"])
        self.assertEqual(len(preview["runs"]), 3)
        self.assertFalse(any((self.run_dir(run_id) / "archived.json").exists()
                             for run_id in self.run_ids))
        self.assertEqual(preview["runs"][0]["archive_bytes"], None)

        result = archive_logs(self.root)
        archived_ids = {item["run_id"] for item in result["runs"]}
        self.assertEqual(archived_ids, set(self.run_ids[:-1]))
        for run_id in self.run_ids[:-1]:
            self.assertTrue((self.run_dir(run_id) / "archived.json").is_file())
            self.assertTrue((self.run_dir(run_id) / "check.json").is_file())
            self.assertFalse((self.run_dir(run_id) / "gate-0.txt").exists())
        latest = self.run_dir(self.run_ids[-1])
        self.assertFalse((latest / "archived.json").exists())
        self.assertTrue((latest / "gate-0.txt").is_file())

        # Plain-text directory archive: original log files are kept uncompressed.
        item = result["runs"][0]
        archive_path = self.root / item["archive"]
        self.assertTrue(archive_path.is_dir())
        self.assertTrue((archive_path / "gate-0.txt").is_file())
        self.assertIn("ok", (archive_path / "gate-0.txt").read_text(encoding="utf-8"))
        self.assertFalse(list(archive_path.rglob("*.gz")))
        self.assertFalse(list(archive_path.rglob("*.zip")))
        stub = read_json(self.root, task_path("archive", f"runs/{item['run_id']}/archived.json"))
        self.assertEqual(stub["sha256"], item["sha256"])
        self.assertIn("gate-0.txt", stub["files"])
        self.assertEqual(stub["format"], "plain-files")
        self.assertEqual(stub["kept"], ["check.json"])

        # task state remains untouched; last_check run is still protected/readable.
        current = load_task(self.root, "archive")
        self.assertEqual(current["runs"], old_task["runs"])
        self.assertEqual(current["last_check"], last_check)
        shown = show_logs(self.root, "archive", self.run_ids[0])
        self.assertIsNotNone(shown["check"])
        self.assertEqual(shown["archived"]["task_id"], "archive")
        self.assertIn("gate-0.txt", shown["archived_files"])
        self.assertEqual(summarize_logs(self.root)["tasks"][0]["archived_run_count"], 3)

        # Second call is idempotent.
        self.assertEqual(archive_logs(self.root)["runs"], [])
        index = read_json(self.root, ".harness/logs/archive/index.json")
        self.assertEqual(sum(entry["type"] == "run" for entry in index["entries"]), 3)

    def test_max_runs_per_task_and_protection(self):
        set_retention(self.root, archive_after_days=999,
                      max_runs_per_task=2)
        result = archive_logs(self.root)
        self.assertEqual(len(result["runs"]), 2)
        # latest is never selected; its latest check is protected.
        self.assertFalse((self.run_dir(self.run_ids[-1]) / "archived.json").exists())
        with self.assertRaises(HarnessError):
            archive_logs(self.root, "archive", self.run_ids[-1])

    def test_max_total_mb_can_trigger_archive(self):
        set_retention(self.root, archive_after_days=999,
                      max_runs_per_task=100, max_total_mb=0)
        result = archive_logs(self.root)
        self.assertTrue(result["runs"])
        self.assertFalse((self.run_dir(self.run_ids[-1]) / "archived.json").exists())

    def test_events_rotate_and_are_still_readable(self):
        set_retention(self.root, max_events_mb=0.0001)
        out = archive_logs(self.root)
        self.assertTrue(out["events"]["rotated"], out)
        archive = self.root / out["events"]["archive"]
        self.assertTrue(archive.is_file())
        self.assertEqual(archive.suffix, ".jsonl")
        original = archive.read_text(encoding="utf-8")
        self.assertIn("check.finished", original)
        self.assertEqual(read_json(self.root, ".harness/config.json")["schema_version"], 1)
        from harnesskit.events import read_events
        active = read_events(self.root)
        self.assertIn("logs.archived", [event.get("event") for event in active])

    def test_auto_after_check_respects_enabled(self):
        set_retention(self.root, enabled=True, archive_after_days=0)
        result = check(self.root, "archive")
        self.assertTrue(result["passed"])
        self.assertTrue((self.run_dir(self.run_ids[0]) / "archived.json").is_file())
        self.assertFalse((self.run_dir(result["id"]) / "archived.json").exists())

    def test_retention_settings_validation(self):
        settings = retention_settings(self.root)
        self.assertIn("keep_latest_runs", settings)
        set_retention(self.root, keep_latest_runs=-1)
        with self.assertRaises(HarnessError):
            retention_settings(self.root)

    def test_cli_logs_archive_dry_run_and_apply(self):
        set_retention(self.root, archive_after_days=0)
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), "logs", "archive", "--dry-run"])
        self.assertEqual(code, 0)
        preview = json.loads(out.getvalue())
        self.assertTrue(preview["dry_run"])
        self.assertEqual(len(preview["runs"]), 3)
        self.assertFalse((self.run_dir(self.run_ids[0]) / "archived.json").exists())
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), "logs", "archive"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out.getvalue())["runs"]), 3)
        self.assertTrue((self.run_dir(self.run_ids[0]) / "archived.json").exists())


if __name__ == "__main__":
    unittest.main()
