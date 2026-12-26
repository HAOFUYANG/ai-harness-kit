"""Fingerprint excludes Harness-managed files so upgrades do not stale checks."""
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.install import install
from harnesskit.progress import build_task_progress
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import check, finish, load_task, new_task


class ManagedFingerprintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "AGENTS.md").write_text("# 项目自有规则\n\n- 保留手写规则\n", encoding="utf-8")
        (self.root / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        new_task(self.root, "starlink-task-quick", "managed fingerprint", task_id="managed", acceptance=["ok"])
        self.assertTrue(check(self.root, "managed")["passed"])

    def _current(self):
        return build_task_progress(self.root, load_task(self.root, "managed"))["check_is_current"]

    def test_touching_harness_owned_files_keeps_check_current(self):
        self.assertTrue(self._current())
        manifest_files = read_json(self.root, ".harness/manifest.json")["files"]
        self.assertIn(".opencode/commands/starlink-task-quick.md", manifest_files)
        self.assertEqual(manifest_files["AGENTS.md"]["kind"], "block")
        # Managed commands/roles are rewritten by an upgrade.
        path = self.root / ".opencode/commands/starlink-task-quick.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n升级刷新\n", encoding="utf-8")
        self.assertTrue(self._current())
        # The managed marker block in AGENTS.md changes while user text stays.
        agents = self.root / "AGENTS.md"
        text = agents.read_text(encoding="utf-8")
        agents.write_text(text.replace("## starlink-harness ", "## starlink-harness 0.0.0 ", 1),
                          encoding="utf-8")
        self.assertTrue(self._current())
        self.assertEqual(finish(self.root, "managed", "已核验")["status"], "done")

    def test_project_and_user_owned_files_still_invalidate_check(self):
        # User-authored text outside the managed block counts as project source.
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "\n- 新增项目规则\n", encoding="utf-8")
        self.assertFalse(self._current())
        self.assertTrue(check(self.root, "managed")["passed"])

        # A user-owned file next to harness commands is not in the manifest.
        extra = self.root / ".opencode/commands/my-command.md"
        extra.write_text("custom command", encoding="utf-8")
        self.assertFalse(self._current())
        self.assertTrue(check(self.root, "managed")["passed"])

        (self.root / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.assertFalse(self._current())
        with self.assertRaisesRegex(HarnessError, "已变化"):
            finish(self.root, "managed", "需要重新检查")


if __name__ == "__main__":
    unittest.main()
