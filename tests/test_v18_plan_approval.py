"""Complex-plan confirmation and quick autonomous development policy."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.cli import main
from harnesskit.install import install
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import (
    approve_plan, check, load_task, loop, new_task, task_context, task_path,
)
from harnesskit.templates import task_command_text, workflow_text

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"


class PlanApprovalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "package.json").write_text(json.dumps({
            "name": "fixture", "version": "1.0.0", "scripts": {},
        }), encoding="utf-8")
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{
            "name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
            "stage": "generic", "timeout_seconds": 30,
        }]
        atomic(self.root, ".harness/config.json", encoded(cfg))

    def write_plan(self, task_id, content="# 开发方案\n\n- 范围、契约、步骤与回滚\n"):
        (self.root / task_path(task_id, "plan.md")).write_text(content, encoding="utf-8")

    def test_complex_requires_plan_and_user_confirmation(self):
        task = new_task(self.root, COMPLEX, "复杂改动", "complex-one", acceptance=["ok"])
        context = task_context(self.root, task["id"])
        self.assertTrue(context["plan_approval"]["required"])
        self.assertFalse(context["plan_approval"]["plan_ready"])
        self.assertFalse(context["plan_approval"]["approved"])
        self.assertEqual(context["state"], "needs_plan_approval")
        self.assertTrue(any("plan.md" in action for action in context["next_actions"]))
        self.assertFalse(any("运行 check" in action for action in context["next_actions"]))
        with self.assertRaisesRegex(HarnessError, "plan.md"):
            check(self.root, task["id"])

    def test_approval_validates_plan_and_tracks_plan_changes(self):
        task = new_task(self.root, COMPLEX, "复杂改动", "complex-two", acceptance=["ok"])
        with self.assertRaisesRegex(HarnessError, "模板"):
            approve_plan(self.root, task["id"], "产品负责人")
        self.write_plan(task["id"])
        with self.assertRaisesRegex(HarnessError, "confirmed-by"):
            approve_plan(self.root, task["id"], "   ")
        approved = approve_plan(self.root, task["id"], "产品负责人", "方案已确认")
        self.assertTrue(approved["plan_approval"]["approved"])
        self.assertEqual(approved["plan_approval"]["confirmed_by"], "产品负责人")
        context = task_context(self.root, task["id"])
        self.assertEqual(context["state"], "needs_check")
        self.assertTrue(context["plan_approval"]["approved"])
        report = check(self.root, task["id"])
        self.assertTrue(report["passed"])
        events = (self.root / ".harness/logs/events.jsonl").read_text(encoding="utf-8")
        self.assertIn("task.plan_approved", events)

        self.write_plan(task["id"], "# 开发方案\n\n- 用户确认后方案又被改了\n")
        stale = task_context(self.root, task["id"])
        self.assertFalse(stale["plan_approval"]["approved"])
        self.assertTrue(stale["plan_approval"]["stale"])
        self.assertIn("已变化", " ".join(stale["next_actions"]))
        with self.assertRaisesRegex(HarnessError, "已变化"):
            check(self.root, task["id"])
        approve_plan(self.root, task["id"], "产品负责人", "修订方案确认")
        self.assertTrue(check(self.root, task["id"])["passed"])

    def test_quick_can_develop_without_plan_or_approval(self):
        task = new_task(self.root, QUICK, "小改动", "quick-one", acceptance=["ok"])
        context = task_context(self.root, task["id"])
        self.assertFalse(context["plan_approval"]["required"])
        self.assertFalse(context["plan_approval"]["approved"])
        self.assertEqual(context["state"], "needs_check")
        self.assertTrue(check(self.root, task["id"])["passed"])

    def test_loop_requires_approval_before_running_worker(self):
        task = new_task(self.root, COMPLEX, "复杂改动", "complex-loop", acceptance=["ok"])
        self.write_plan(task["id"])
        marker = self.root / "worker-ran.txt"
        worker = [sys.executable, "-c",
                  "from pathlib import Path; Path('worker-ran.txt').write_text('x')"]
        with self.assertRaisesRegex(HarnessError, "plan.md"):
            loop(self.root, task["id"], worker, rounds=1, timeout=10)
        self.assertFalse(marker.exists())
        approve_plan(self.root, task["id"], "产品负责人")
        result = loop(self.root, task["id"], worker, rounds=1, timeout=10)
        self.assertEqual(result["reason"], "checks_passed")
        self.assertTrue(marker.exists())

    def test_reclassify_to_complex_requires_plan_confirmation(self):
        task = new_task(self.root, QUICK, "范围扩大", "upgrade-one", acceptance=["ok"])
        from harnesskit.tasks import reclassify
        reclassify(self.root, task["id"], COMPLEX, "范围扩大")
        with self.assertRaisesRegex(HarnessError, "plan.md"):
            check(self.root, task["id"])
        self.write_plan(task["id"])
        approve_plan(self.root, task["id"], "产品负责人")
        self.assertTrue(check(self.root, task["id"])["passed"])

    def test_workflow_and_command_texts_state_confirmation_policy(self):
        quick_text = workflow_text(QUICK)
        complex_text = workflow_text(COMPLEX)
        self.assertIn("直接自主开发", quick_text)
        self.assertIn("无需等待用户确认", quick_text)
        self.assertIn("task approve-plan", complex_text)
        self.assertIn("用户明确确认", complex_text)
        quick_command = task_command_text(QUICK, "opencode")
        complex_command = task_command_text(COMPLEX, "opencode")
        self.assertIn("直接自主开发", quick_command)
        self.assertIn("无需等待用户确认", quick_command)
        self.assertIn("task approve-plan", complex_command)
        self.assertIn("用户未明确确认前不得进入实现", complex_command)
        self.assertIn("非交互运行禁止调用 question", complex_command)
        self.assertIn("无法取得确认时停在方案阶段", complex_command)

    def test_complex_progress_state_reports_plan_approval(self):
        task = new_task(self.root, COMPLEX, "复杂改动", "complex-progress", acceptance=["ok"])
        progress = read_json(self.root, task_path(task["id"], "progress.auto.json"))
        self.assertEqual(progress["state"], "needs_plan_approval")
        self.assertIn("方案待用户确认", progress["summary"])
        self.write_plan(task["id"])
        approve_plan(self.root, task["id"], "产品负责人")
        progress = read_json(self.root, task_path(task["id"], "progress.auto.json"))
        self.assertEqual(progress["state"], "needs_check")
        self.assertTrue(progress["plan_approval"]["approved"])
        self.assertEqual(load_task(self.root, task["id"])["plan_approval"]["confirmed_by"], "产品负责人")

    def test_approve_plan_cli_records_confirmation(self):
        task = new_task(self.root, COMPLEX, "复杂改动", "complex-cli", acceptance=["ok"])
        self.write_plan(task["id"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--project", str(self.root), "task", "approve-plan", task["id"],
                         "--confirmed-by", "产品负责人", "--summary", "用户已确认方案"])
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["plan_approval"]["approved"])
        self.assertEqual(payload["plan_approval"]["confirmed_by"], "产品负责人")
        self.assertEqual(payload["plan_approval"]["summary"], "用户已确认方案")


if __name__ == "__main__":
    unittest.main()
