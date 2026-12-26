"""Tests for task claim, checkpoint, handoff and progress behavior."""
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.install import install
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import (
    check, checkpoint_task, claim_task, finish, load_progress, load_task, new_task,
)


class CheckpointTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])

    def test_claim_checkpoint_and_handoff(self):
        new_task(self.root, "starlink-task-complex", "跨人续接", "handoff", acceptance=["完成实现"])
        claimed = claim_task(self.root, "handoff", "alice")
        self.assertEqual(claimed["owner"], "alice")
        self.assertEqual(claimed["status"], "in_progress")
        with self.assertRaises(HarnessError):
            claim_task(self.root, "handoff", "carol")
        claimed_force = claim_task(self.root, "handoff", "carol", force=True)
        self.assertEqual(claimed_force["owner"], "carol")

        result = checkpoint_task(
            self.root, "handoff", "已完成接口草稿，下一步补测试",
            by="alice", done=["API 草稿"], verified=["type-check"], not_done=["测试"],
            blockers=["等产品确认"], next_steps=["补测试", "跑 check"],
            branch="feat/handoff", head_commit="abc123", owner="alice",
        )
        self.assertEqual(result["handoff_path"],
                         ".harness/tasks/handoff/handoffs/H-0001.md")
        self.assertTrue((self.root / result["handoff_path"]).is_file())
        progress = load_progress(self.root, "handoff")
        self.assertEqual(progress["summary"], "已完成接口草稿，下一步补测试")
        self.assertEqual(progress["verified"], ["type-check"])
        self.assertEqual(progress["next_steps"], ["补测试", "跑 check"])
        task = load_task(self.root, "handoff")
        self.assertEqual(task["last_progress_by"], "alice")
        self.assertEqual(task["owner"], "alice")
        self.assertEqual(task["next_steps"], ["补测试", "跑 check"])

        result2 = checkpoint_task(
            self.root, "handoff", "移交给 bob", by="alice", handoff_to="bob",
            next_steps=["补测试"], owner="alice",
        )
        self.assertEqual(result2["handoff_path"],
                         ".harness/tasks/handoff/handoffs/H-0002.md")
        self.assertEqual(load_task(self.root, "handoff")["owner"], "bob")
        events = (self.root / ".harness/logs/events.jsonl").read_text(encoding="utf-8")
        self.assertIn("task.checkpoint", events)
        self.assertIn("task.handoff", events)

    def test_checkpoint_does_not_invalidate_check_evidence(self):
        new_task(self.root, "starlink-task-quick", "checkpoint fingerprint", "fingerprint",
                 acceptance=["ok"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        report = check(self.root, "fingerprint")
        self.assertTrue(report["passed"])
        checkpoint_task(self.root, "fingerprint", "checked and handed off", by="alice",
                        next_steps=["继续"])
        finished = finish(self.root, "fingerprint", "证据仍有效，交付")
        self.assertEqual(finished["status"], "done")

    def test_checkpoint_rejects_done_task(self):
        new_task(self.root, "starlink-task-quick", "done task", "done-check", acceptance=["ok"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        check(self.root, "done-check")
        finish(self.root, "done-check", "ok")
        with self.assertRaises(HarnessError):
            checkpoint_task(self.root, "done-check", "too late")


if __name__ == "__main__":
    unittest.main()
