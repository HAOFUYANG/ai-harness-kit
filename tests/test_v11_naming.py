"""Branch-scoped task naming and readable run identifiers."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from harnesskit.install import install
from harnesskit.storage import atomic, encoded, read_json
from harnesskit.tasks import (
    _branch_slug, approve_plan, build_task_index, check, current_branch, load_task, new_task, task_path,
)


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
        self.task = new_task(self.root, "starlink-task-complex", "新增度量效能模块", acceptance=["ok"])
        plan = self.root / task_path(self.task["id"], "plan.md")
        plan.write_text("# 计划\n\n- 拆分度量模块并补齐测试\n", encoding="utf-8")
        approve_plan(self.root, self.task["id"], "测试用户")

    def test_task_id_readable_and_explicit_ids_still_work(self):
        task_id = self.task["id"]
        self.assertRegex(task_id, r"^default/01-\d{8}T\d{6}-新增度量效能模块$")
        self.assertEqual(self.task["branch"], "default")
        self.assertTrue((self.root / task_path(task_id, "brief.md")).is_file())
        self.assertEqual(load_task(self.root, task_id)["title"], "新增度量效能模块")

        explicit = new_task(self.root, "starlink-task-quick", "custom", task_id="legacy-style-id",
                            acceptance=["ok"])
        self.assertEqual(explicit["id"], "legacy-style-id")
        self.assertNotIn("branch", explicit)
        self.assertTrue((self.root / task_path("legacy-style-id", "brief.md")).is_file())

    def test_tasks_follow_current_git_branch_with_sequence_and_timestamp(self):
        fake_branch = SimpleNamespace(returncode=0, stdout="feat/login\n", stderr="")
        with patch("harnesskit.tasks.subprocess.run", return_value=fake_branch):
            first = new_task(self.root, "starlink-task-quick", "修复登录跳转", acceptance=["ok"])
            second = new_task(self.root, "starlink-task-complex", "补充登录测试", acceptance=["ok"],
                              depends_on=[first["id"]])
        self.assertRegex(first["id"], r"^feat/login/01-\d{8}T\d{6}-修复登录跳转$")
        self.assertRegex(second["id"], r"^feat/login/02-\d{8}T\d{6}-补充登录测试$")
        self.assertEqual(first["branch"], "feat/login")
        self.assertEqual(second["depends_on"], [first["id"]])
        self.assertTrue((self.root / ".harness/tasks/feat/login" / first["id"].rsplit("/", 1)[1]
                         / "brief.md").is_file())
        self.assertEqual(load_task(self.root, first["id"])["title"], "修复登录跳转")
        self.assertTrue(check(self.root, first["id"])["passed"])
        ids = {item["id"] for item in build_task_index(self.root)["tasks"]}
        self.assertTrue({first["id"], second["id"], self.task["id"]} <= ids)
        self.assertIn(task_path(first["id"], "brief.md"), [
            path.relative_to(self.root).as_posix()
            for path in (self.root / ".harness/tasks").rglob("brief.md")
        ])

    def test_branch_sanitization_and_default_fallbacks(self):
        self.assertEqual(_branch_slug("Feature/Fix Login!!"), "feature/fix-login")
        self.assertEqual(_branch_slug("release/v1.2"), "release/v1-2")
        self.assertEqual(_branch_slug("../../etc/passwd"), "etc/passwd")
        self.assertEqual(_branch_slug("feat/a/b/c/d/e"), "feat/a/b/c")
        self.assertEqual(_branch_slug(""), "default")
        detached = SimpleNamespace(returncode=1, stdout="", stderr="")
        with patch("harnesskit.tasks.subprocess.run", return_value=detached):
            self.assertEqual(current_branch(self.root), "default")
        with patch("harnesskit.tasks.subprocess.run", side_effect=OSError("no git")):
            self.assertEqual(current_branch(self.root), "default")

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
