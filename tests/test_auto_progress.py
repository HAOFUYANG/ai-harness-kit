"""Tests for the derived progress.auto.json generated from task state."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from harnesskit.cli import main
from harnesskit.install import install
from harnesskit.progress import build_task_progress
from harnesskit.storage import atomic, encoded, read_json
from harnesskit.tasks import (
    check, delegate, finish, load_task, new_task, save_task, task_path,
)


class AutoProgressTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        new_task(self.root, "quick", "auto task", "auto", acceptance=["ok"])

    def progress(self):
        return read_json(self.root, task_path("auto", "progress.auto.json"))

    def test_progress_is_created_and_matches_state(self):
        data = self.progress()
        self.assertEqual(data["state"], "needs_check")
        self.assertEqual(data["check_is_current"], False)
        self.assertIn("check", " ".join(data["next_actions"]))
        self.assertEqual(data["subtasks"]["total"], 0)
        self.assertEqual(data["acceptance"], ["ok"])
        self.assertEqual(data["as_of"], load_task(self.root, "auto")["updated_at"])

        report = check(self.root, "auto")
        data = self.progress()
        self.assertEqual(data["state"], "ready_to_finish")
        self.assertEqual(data["check_is_current"], True)
        self.assertEqual(data["last_check"]["id"], report["id"])
        self.assertEqual(data["last_check"]["gates"][0]["name"], "ok")
        self.assertIn("task finish", " ".join(data["next_actions"]))

        # A source edit after check is visible; the next task-state write updates the forecast.
        (self.root / "changed.txt").write_text("changed", encoding="utf-8")
        stale = build_task_progress(self.root, load_task(self.root, "auto"))
        self.assertFalse(stale["check_is_current"])
        self.assertEqual(stale["state"], "stale_check")
        save_task(self.root, load_task(self.root, "auto"))
        self.assertEqual(self.progress()["state"], "stale_check")
        check(self.root, "auto")
        self.assertEqual(finish(self.root, "auto", "done")["status"], "done")
        self.assertEqual(self.progress()["state"], "done")
        self.assertEqual(self.progress()["next_actions"], ["任务已完成，无需继续"])

    def test_subtask_and_delegate_are_projected_without_extra_manual(self):
        new_task(self.root, "complex", "complex", "complex", acceptance=["ok"])
        child = delegate(self.root, "complex", "backend", "实现", "src/a.py", [])
        data = self.progress_for("complex")
        self.assertEqual(data["subtasks"]["total"], 1)
        self.assertEqual(data["subtasks"]["collected"], 0)
        self.assertEqual(data["subtasks"]["uncollected"][0]["id"], child["id"])
        self.assertEqual(data["state"], "needs_check")
        self.assertIn("未收尾子任务", " ".join(data["next_actions"]))

    def progress_for(self, task_id):
        return read_json(self.root, task_path(task_id, "progress.auto.json"))

    def test_task_progress_cli_includes_derived_live_summary(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), "task", "progress", "auto"])
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["derived"]["state"], "needs_check")
        self.assertEqual(payload["derived"]["task_id"], "auto")
        # The read-only command does not modify files.
        before = (self.root / task_path("auto", "progress.auto.json")).read_bytes()
        with redirect_stdout(io.StringIO()):
            main(["--project", str(self.root), "task", "progress", "auto"])
        self.assertEqual(before, (self.root / task_path("auto", "progress.auto.json")).read_bytes())


if __name__ == "__main__":
    unittest.main()
