"""Tests for Harness v0.5 memory and task handoff/progress."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from harnesskit.install import install
from harnesskit.memory import (
    add_memory, approve_memory, get_memory, list_memory, load_memory_index,
    search_memory, stale_memory, supersede_memory,
)
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import (
    check, checkpoint_task, claim_task, finish, load_progress, load_task, new_task,
)
from harnesskit.cli import main
from harnesskit.tasks import task_path


class MemoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])

    def test_memory_candidate_approval_search_supersede_and_stale(self):
        entry = add_memory(
            self.root, "lesson", "登录密码不能用 trim",
            "输入密码的前后空格不能删除；保留原始输入。",
            tags=["login", "password"], paths=["src/views/login/index.vue"],
            source_task="task-1",
        )
        self.assertEqual(entry["id"], "L-0001")
        self.assertEqual(entry["status"], "candidate")
        self.assertEqual(search_memory(self.root, "密码"), [])  # candidate not recalled
        found = search_memory(self.root, "密码", status="candidate")
        self.assertEqual([item["id"] for item in found], ["L-0001"])

        approved = approve_memory(self.root, "L-0001")
        self.assertEqual(approved["status"], "active")
        active = search_memory(self.root, "密码 login")
        self.assertEqual([item["id"] for item in active], ["L-0001"])
        self.assertIn("结论", active[0]["excerpt"] + get_memory(self.root, "L-0001")["body"])
        self.assertEqual(len(list_memory(self.root, status="active")), 1)

        decision = add_memory(self.root, "decision", "登录页只改单文件",
                              "不要改登录 API。", status="active")
        self.assertEqual(decision["id"], "ADR-0001")
        self.assertEqual(decision["path"], ".harness/memory/decisions/ADR-0001.md")

        replacement = add_memory(self.root, "lesson", "新密码规则",
                                 "这条替代 L-0001。", status="active")
        self.assertEqual(replacement["id"], "L-0002")
        old = supersede_memory(self.root, "L-0001", "L-0002")
        self.assertEqual(old["status"], "superseded")
        self.assertEqual(old["superseded_by"], "L-0002")
        self.assertNotIn("L-0001", [item["id"] for item in search_memory(self.root, "密码")])

        marked = stale_memory(self.root, "L-0002")
        self.assertEqual(marked["status"], "stale")
        index = load_memory_index(self.root)
        self.assertEqual(len(index["entries"]), 3)

    def test_memory_validation_and_missing_ids(self):
        with self.assertRaises(HarnessError):
            add_memory(self.root, "lesson", "x", "  ")
        with self.assertRaises(HarnessError):
            get_memory(self.root, "L-9999")
        with self.assertRaises(HarnessError):
            search_memory(self.root, "")

    def test_memory_cli_add_approve_search(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), "memory", "add", "--type", "lesson",
                         "--title", "CLI memory", "--body", "CLI body text", "--tag", "cli"])
        self.assertEqual(code, 0)
        entry = json.loads(out.getvalue())
        self.assertEqual(entry["id"], "L-0001")
        self.assertEqual(entry["status"], "candidate")

        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), "memory", "approve", "L-0001"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "active")

        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--project", str(self.root), "memory", "search", "CLI"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())[0]["id"], "L-0001")


class CheckpointTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])

    def test_claim_checkpoint_and_handoff(self):
        new_task(self.root, "complex", "跨人续接", "handoff", acceptance=["完成实现"])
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
        new_task(self.root, "quick", "checkpoint fingerprint", "fingerprint",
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
        new_task(self.root, "quick", "done task", "done-check", acceptance=["ok"])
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
