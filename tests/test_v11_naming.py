"""Readable automatically generated task, subtask, and run identifiers."""
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.install import install
from harnesskit.storage import atomic, encoded, read_json
from harnesskit.tasks import check, delegate, load_task, new_task, task_path


class ReadableNamingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        self.task = new_task(self.root, "complex", "新增度量效能模块", acceptance=["ok"])

    def test_task_id_readable_and_explicit_ids_still_work(self):
        task_id = self.task["id"]
        self.assertRegex(task_id, r"^\d{8}-complex-新增度量效能模块-[0-9a-f]{4}$")
        self.assertTrue((self.root / task_path(task_id, "brief.md")).is_file())
        self.assertEqual(load_task(self.root, task_id)["title"], "新增度量效能模块")

        explicit = new_task(self.root, "quick", "custom", task_id="legacy-style-id",
                            acceptance=["ok"])
        self.assertEqual(explicit["id"], "legacy-style-id")
        self.assertTrue((self.root / task_path("legacy-style-id", "brief.md")).is_file())

    def test_subtask_id_uses_sequence_role_slug_and_suffix(self):
        child = delegate(self.root, self.task["id"], "frontend", "指标卡片", "src", [])
        self.assertRegex(child["id"], r"^01-frontend-指标卡片-[0-9a-f]{4}$")
        self.assertTrue(
            (self.root / task_path(self.task["id"], f"subtasks/{child['id']}/handoff.md")).is_file()
        )
        second = delegate(self.root, self.task["id"], "qa", "回归检查", "tests", [])
        self.assertTrue(second["id"].startswith("02-qa-回归检查-"))

    def test_run_id_uses_sequence_utc_timestamp_check_and_suffix(self):
        report = check(self.root, self.task["id"])
        self.assertRegex(
            report["id"], r"^001-\d{8}T\d{6}Z-check-[0-9a-f]{4}$"
        )
        self.assertTrue(
            (self.root / task_path(self.task["id"], f"runs/{report['id']}/check.json")).is_file()
        )
        second = check(self.root, self.task["id"])
        self.assertTrue(second["id"].startswith("002-"))
        self.assertEqual(load_task(self.root, self.task["id"])["runs"],
                         [report["id"], second["id"]])


if __name__ == "__main__":
    unittest.main()
