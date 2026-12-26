"""Workflow-scoped context policy, task context pack, and completion evidence."""
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.definitions import load_catalog
from harnesskit.install import install
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import (
    check, delegate, finish, load_task, loop, new_task, reclassify, record_evidence,
    review_subtask, task_context, task_path,
)
from harnesskit.templates import task_command_text, workflow_text


class ContextPolicyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))

    def test_builtin_workflow_context_policies_are_distinct(self):
        workflows = load_catalog(self.root)["workflows"]
        quick = workflows["quick"]["context_policy"]
        bugfix = workflows["bugfix"]["context_policy"]
        complex_policy = workflows["complex"]["context_policy"]
        self.assertEqual(quick["strategy"], "minimal-just-in-time")
        self.assertEqual(bugfix["strategy"], "evidence-first")
        self.assertEqual(complex_policy["strategy"], "survey-then-decide")
        self.assertNotIn("analysis_topics", quick)
        self.assertNotIn("analysis_topics", complex_policy)
        self.assertEqual(set(bugfix["required_evidence"]),
                         {"reproduction", "root_cause", "regression"})
        self.assertTrue(workflows["complex"]["subagent_policy"]["review_required"])
        self.assertIn("minimal-just-in-time", workflow_text("quick", workflows["quick"]))
        self.assertIn("evidence-first", workflow_text("bugfix", workflows["bugfix"]))

    def test_task_context_is_mode_specific_and_surfaces_missing_evidence(self):
        quick = new_task(self.root, "quick", "新增筛选", acceptance=["筛选结果正确"])
        context = task_context(self.root, quick["id"], "backend")
        must_paths = [item["path"] for item in context["must_read"]]
        self.assertFalse(any("/analysis/" in path for path in must_paths + context["optional_read"]))
        self.assertFalse(any("prompts/shared" in path for path in must_paths))
        self.assertNotIn(f".harness/tasks/{quick['id']}/plan.md", must_paths)
        self.assertIn(f".harness/tasks/{quick['id']}/plan.md", context["optional_read"])
        for support in (".harness/README.md", ".harness/config.json",
                        ".harness/custom/README.md", ".harness/prompts/README.md"):
            self.assertIn(support, context["optional_read"])
        self.assertEqual(context["role"], {"id": "backend"})
        self.assertEqual(context["pending_evidence"], [])
        self.assertGreater(context["read_chars"], 0)

        complex_task = new_task(self.root, "complex", "重构状态机", acceptance=["兼容旧数据"])
        complex_context = task_context(self.root, complex_task["id"], "architect")
        self.assertNotIn("analysis_topics", complex_context["context_policy"])
        must_paths = [item["path"] for item in complex_context["must_read"]]
        self.assertFalse(any("/analysis/" in path for path in must_paths))
        self.assertIn(f".harness/tasks/{complex_task['id']}/plan.md", must_paths)
        self.assertEqual(set(complex_context["pending_evidence"]),
                         {"requirements", "architecture", "risks"})
        self.assertTrue(complex_context["review_required"])
        self.assertFalse(complex_context["review_satisfied"])

        starlink = new_task(self.root, "starlink-task", "新增订单接口", acceptance=["接口可调用"])
        starlink_context = task_context(self.root, starlink["id"], "developer")
        starlink_paths = [item["path"] for item in starlink_context["must_read"]]
        self.assertIn(".harness/skills/starlink-task/SKILL.md", starlink_paths)
        self.assertIn(".harness/roles/developer.md", starlink_paths)
        self.assertEqual(starlink_context["workflow"]["skill_files"],
                         [".harness/skills/starlink-task/SKILL.md"])
        self.assertEqual(set(starlink_context["pending_evidence"]),
                         {"implementation", "verification"})
        self.assertTrue(starlink_context["review_required"])
        starlink_steps = load_catalog(self.root)["workflows"]["starlink-task"]["steps"]
        self.assertTrue(all(step.get("roles") for step in starlink_steps))
        self.assertTrue(starlink_steps[1]["uses"])
        self.assertTrue(any("相关历史任务" in item for item in
                            starlink_context["context_policy"]["required_reads"]))
        self.assertIn("无关历史任务", starlink_context["context_policy"]["deferred_reads"])
        self.assertIn("depends_on", starlink_steps[0]["description"])
        self.assertEqual([step["id"] for step in starlink_context["steps"]],
                         ["scope", "skill-plan", "implement", "verify"])
        self.assertEqual([step["id"] for step in
                          task_context(self.root, starlink["id"], "reviewer")["steps"]],
                         ["review"])

    def test_workflow_steps_bind_roles_and_context_filters_by_role(self):
        workflows = load_catalog(self.root)["workflows"]
        for workflow_id in ("quick", "complex", "bugfix", "research", "starlink-task"):
            workflow = workflows[workflow_id]
            roles = set(workflow["roles"])
            covered = set()
            for step in workflow["steps"]:
                self.assertTrue(step.get("roles"), f"{workflow_id}/{step['id']}")
                self.assertTrue(set(step["roles"]) <= roles, workflow_id)
                covered.update(step["roles"])
            self.assertEqual(covered, roles, workflow_id)

        quick = new_task(self.root, "quick", "角色过滤", acceptance=["ok"])
        backend = task_context(self.root, quick["id"], "backend")
        self.assertEqual([step["id"] for step in backend["steps"]],
                         ["step-1", "step-2", "step-3"])
        qa = task_context(self.root, quick["id"], "qa")
        self.assertEqual([step["id"] for step in qa["steps"]], ["step-3"])
        lead = task_context(self.root, quick["id"], "lead")
        self.assertEqual([step["id"] for step in lead["steps"]], ["step-1", "step-3"])
        self.assertEqual(lead["steps_total"], 3)
        self.assertTrue(all("roles" in step for step in lead["steps"]))
        self.assertNotIn("defaulted", lead["role"])

    def test_task_context_defaults_to_lead_and_loads_its_prompt(self):
        quick = new_task(self.root, "quick", "默认角色", acceptance=["ok"])
        context = task_context(self.root, quick["id"])
        self.assertEqual(context["role"], {"id": "lead", "defaulted": True})
        must_paths = [item["path"] for item in context["must_read"]]
        self.assertIn(".harness/roles/lead.md", must_paths)
        self.assertEqual([step["id"] for step in context["steps"]], ["step-1", "step-3"])

        research = new_task(self.root, "research", "默认首个角色", acceptance=["ok"])
        research_context = task_context(self.root, research["id"])
        # research declares no lead role: its first declared role is used.
        self.assertEqual(research_context["role"], {"id": "product", "defaulted": True})
        self.assertIn(".harness/roles/product.md",
                      [item["path"] for item in research_context["must_read"]])
        self.assertEqual([step["id"] for step in research_context["steps"]], ["step-1", "step-4"])

        with self.assertRaisesRegex(HarnessError, "未知角色"):
            task_context(self.root, quick["id"], "not-a-role")

    def test_standards_pack_is_installed_and_routed_by_workflow_and_role(self):
        catalog = read_json(self.root, ".harness/runtime/harnesskit/standards_catalog.json")
        self.assertIn("enterprise-harness", catalog["packs"])
        self.assertTrue(
            (self.root / ".harness/standards/enterprise-harness/design-rules/"
             "general-principles-standard.md").is_file())
        self.assertTrue(all(path.suffix == ".md" for path in
                            (self.root / ".harness/standards").rglob("*") if path.is_file()))
        context_map = catalog["packs"]["enterprise-harness"]
        routed = {path for section in ("workflows", "roles")
                  for profile in context_map[section].values()
                  for key in ("must_read", "optional")
                  for path in profile.get(key, [])}
        routed |= {path for profile in context_map["roles"].values()
                   for path in profile.get("quick_must_read", [])}
        self.assertEqual(set(context_map["documents"]), routed)

        quick = new_task(self.root, "quick", "规范路由", acceptance=["ok"])
        quick_context = task_context(self.root, quick["id"], "backend")
        self.assertEqual(quick_context["context_policy"]["standard_packs"],
                         ["enterprise-harness"])
        quick_paths = [item["path"] for item in quick_context["standards"]["must_read"]]
        self.assertTrue(any(path.endswith("/general-principles-standard.md") for path in quick_paths))
        self.assertTrue(any(path.endswith("/java-coding-standard.md") for path in quick_paths))
        self.assertEqual(len(quick_paths), 2)  # quick: 总纲 + 角色主规范
        self.assertFalse(any(path.endswith("/api-design-standard.md") for path in quick_paths))
        self.assertTrue(any(path.endswith("/api-design-standard.md")
                            for path in (item["path"] for item in quick_context["standards"]["optional_read"])))
        self.assertFalse(any(path.endswith("/architecture-standard.md") for path in quick_paths))
        self.assertTrue(all(item["exists"] for item in quick_context["standards"]["must_read"]))
        self.assertFalse(quick_context["standards"]["missing"])
        self.assertTrue(any(
            item["path"].startswith(".harness/standards/enterprise-harness/")
            for item in quick_context["must_read"]))

        complex_task = new_task(self.root, "complex", "架构规范路由", acceptance=["ok"])
        complex_context = task_context(self.root, complex_task["id"], "architect")
        complex_paths = [item["path"] for item in complex_context["standards"]["must_read"]]
        self.assertTrue(any(path.endswith("/architecture-standard.md") for path in complex_paths))
        self.assertTrue(any(path.endswith("/domain-design-standard.md") for path in complex_paths))
        self.assertTrue(any(path.endswith("/unit-test-standard.md") for path in complex_paths))
        self.assertTrue(all(item["exists"] for item in complex_context["standards"]["must_read"]))

        # A project-owned pack lives outside the installed enterprise pack.
        # Its catalog is separate from its Markdown documents.
        atomic(self.root, ".harness/custom/standards/project-payment/INDEX.md",
               b"# Project payment standards\n")
        atomic(self.root, ".harness/custom/standards/project-payment/api-change.md",
               b"# API change playbook\n\nCheck backward compatibility.\n")
        atomic(self.root, ".harness/custom/standards_catalog.json", encoded({
            "schema_version": 1,
            "packs": {"project-payment": {
                "title": "Payment project standards",
                "entry": "INDEX.md",
                "documents": {"api-change.md": {"title": "API change playbook", "when": "接口变更"}},
                "workflows": {"payment": {"must_read": ["api-change.md"], "optional": []}},
                "roles": {"backend": {"must_read": ["api-change.md"], "optional": []}},
            }},
        }))
        atomic(self.root, ".harness/custom/workflows/payment.json", encoded({
            "title": "Payment change",
            "roles": ["lead", "backend"],
            "steps": [{"title": "Read project standards and implement", "roles": ["backend"]}],
            "deliverables": ["Code change"],
            "context_policy": {
                "standard_packs": ["enterprise-harness", "project-payment"],
            },
        }))
        payment_task = new_task(self.root, "payment", "支付字段调整", acceptance=["兼容旧调用"])
        payment_context = task_context(self.root, payment_task["id"], "backend")
        custom_docs = [item for item in payment_context["standards"]["must_read"]
                       if item["pack"] == "project-payment"]
        self.assertEqual([item["path"] for item in custom_docs],
                         [".harness/custom/standards/project-payment/api-change.md"])
        self.assertEqual([item["origin"] for item in payment_context["standards"]["packs"]],
                         ["builtin", "custom"])
        self.assertFalse(payment_context["standards"]["missing"])

        # Unknown standard packs are a workflow-definition issue, not a silent typo.
        atomic(self.root, ".harness/custom/workflows/broken-std.json", encoded({
            "title": "Broken pack reference",
            "roles": ["lead"],
            "steps": [{"title": "noop"}],
            "context_policy": {"standard_packs": ["missing-pack"]},
        }))
        issues = load_catalog(self.root)["issues"]
        self.assertTrue(any(issue["code"] == "unknown-standard-pack"
                            and "missing-pack" in issue["message"] for issue in issues))

    def test_quick_command_is_lightweight(self):
        quick_command = task_command_text("quick", "claude")
        self.assertNotIn("task delegate", quick_command)
        self.assertNotIn("required_evidence", quick_command)
        self.assertNotIn("独立审查", quick_command)
        self.assertIn("task reclassify", quick_command)
        self.assertIn("task context", quick_command)
        self.assertIn("task delegate", task_command_text("complex", "claude"))
        workflows = load_catalog(self.root)["workflows"]
        self.assertNotIn("plan.md", workflow_text("quick", workflows["quick"]))
        self.assertNotIn("更新 brief 和 plan", workflow_text("complex", workflows["complex"]))
        self.assertIn("通用约束见 `.harness/CONTRACT.md`", workflow_text("complex"))
        self.assertNotIn("plan.md", workflows["quick"]["required_artifacts"])
        self.assertIn("plan.md", workflows["complex"]["required_artifacts"])

    def test_bugfix_finish_requires_named_source_evidence(self):
        task = new_task(self.root, "bugfix", "修复重复扣款", task_id="bug",
                        acceptance=["重复请求只扣一次"])
        self.assertTrue(check(self.root, "bug")["passed"])
        with self.assertRaisesRegex(HarnessError, "reproduction"):
            finish(self.root, "bug", "已修复")
        for key in ("reproduction", "root_cause"):
            record_evidence(self.root, "bug", key, f"{key} verified", "context.md")
        with self.assertRaisesRegex(HarnessError, "regression"):
            finish(self.root, "bug", "已修复")
        record_evidence(self.root, "bug", "regression", "回归通过", "runs/check.json")
        self.assertEqual(finish(self.root, "bug", "已修复")["status"], "done")

    def test_complex_finish_requires_reviewed_subtask(self):
        task = new_task(self.root, "complex", "重构状态机", task_id="complex",
                        acceptance=["兼容旧数据"])
        for key in ("requirements", "architecture", "risks"):
            record_evidence(self.root, "complex", key, f"{key} verified", "plan.md")
        self.assertTrue(check(self.root, "complex")["passed"])
        with self.assertRaisesRegex(HarnessError, "独立审查"):
            finish(self.root, "complex", "已交付")
        child = delegate(self.root, "complex", "reviewer", "独立复核", "src", [],
                         review_required=True)
        atomic(self.root, task_path("complex", f"subtasks/{child['id']}/result.md"), b"reviewed")
        review_subtask(self.root, "complex", child["id"], "方案与变更已复核")
        from harnesskit.tasks import collect
        collect(self.root, "complex", child["id"])
        self.assertTrue(check(self.root, "complex")["passed"])
        self.assertEqual(finish(self.root, "complex", "已交付")["status"], "done")

    def test_reclassify_updates_policy_and_invalidates_prior_check(self):
        task = new_task(self.root, "quick", "范围扩大", task_id="upgrade", acceptance=["ok"])
        self.assertTrue(check(self.root, "upgrade")["passed"])
        result = reclassify(self.root, "upgrade", "complex", "发现需要跨模块拆分")
        self.assertEqual(result["from"], "quick")
        self.assertEqual(result["to"], "complex")
        reloaded = load_task(self.root, "upgrade")
        self.assertEqual(reloaded["workflow"]["id"], "complex")
        self.assertEqual(reloaded["kind"], "complex")
        self.assertIsNone(reloaded["last_check"])
        self.assertEqual(reloaded["status"], "in_progress")
        self.assertIn("工作流重新分类", (self.root / task_path("upgrade", "context.md")).read_text())
        context = task_context(self.root, "upgrade", "architect")
        self.assertEqual(context["workflow"]["id"], "complex")
        self.assertTrue(context["review_required"])

    def test_loop_feedback_omits_passing_logs_and_bounds_failed_tail(self):
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [
            {"name": "passing", "argv": [sys.executable, "-c",
                                          "print(('P' * 1) + 'ASS_LOGDATA ' * 2000)"],
             "timeout_seconds": 30},
            {"name": "failing", "argv": [sys.executable, "-c",
                                          "print('x' * 30000); print('FAIL_MARKER'); raise SystemExit(2)"],
             "timeout_seconds": 30},
        ]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        new_task(self.root, "quick", "loop feedback", task_id="loopctx", acceptance=["ok"])
        self.assertFalse(check(self.root, "loopctx")["passed"])
        result = loop(self.root, "loopctx", [sys.executable, "-c", "pass"], rounds=1)
        run_id = result["rounds"][0]["run"]
        prompt = (self.root / task_path("loopctx", f"runs/{run_id}/prompt.md")).read_text()
        self.assertIn("FAIL_MARKER", prompt)
        self.assertNotIn("PASS_LOGDATA", prompt)
        self.assertLess(len(prompt), 9000)


if __name__ == "__main__":
    unittest.main()
