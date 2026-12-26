"""Workflow-scoped three-tier reading policy, task context pack and completion evidence."""
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.definitions import load_catalog
from harnesskit.install import install
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import (
    approve_plan, check, finish, load_task, loop, new_task, reclassify, record_evidence,
    task_context, task_path,
)
from harnesskit.templates import task_command_text, workflow_text

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"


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

    def test_only_two_coding_workflows_plus_research(self):
        catalog = load_catalog(self.root)
        self.assertEqual(set(catalog["workflows"]), {QUICK, COMPLEX, "research"})
        self.assertEqual(catalog["issues"], [])
        quick = catalog["workflows"][QUICK]["context_policy"]
        complex_policy = catalog["workflows"][COMPLEX]["context_policy"]
        self.assertEqual(quick["strategy"], "minimal-just-in-time")
        self.assertEqual(complex_policy["strategy"], "survey-then-decide")
        self.assertEqual(quick["contract_read"], "reference")
        self.assertEqual(complex_policy["contract_read"], "required")
        self.assertEqual(quick["standard_packs"], [])
        self.assertEqual(complex_policy["standard_packs"], ["enterprise-harness"])
        self.assertEqual(set(complex_policy["required_evidence"]),
                         {"requirements", "architecture", "risks", "verification"})
        for workflow in catalog["workflows"].values():
            self.assertNotIn("subagent_policy", workflow)
        for policy in (quick, complex_policy):
            self.assertTrue(policy["required_reads"])
            self.assertTrue(policy["reference_reads"])
            self.assertTrue(policy["deferred_reads"])
        quick_text = workflow_text(QUICK, catalog["workflows"][QUICK])
        complex_text = workflow_text(COMPLEX, catalog["workflows"][COMPLEX])
        self.assertIn("三级阅读", quick_text)
        self.assertIn("minimal-just-in-time", quick_text)
        self.assertIn("需要参考时再读", complex_text)
        self.assertIn("标准包：无", quick_text)
        self.assertNotIn("plan.md", quick_text)

    def test_quick_context_keeps_must_read_minimal(self):
        quick = new_task(self.root, QUICK, "新增筛选", acceptance=["筛选结果正确"])
        base = f".harness/tasks/{quick['id']}"
        self.assertFalse((self.root / base / "plan.md").exists())
        context = task_context(self.root, quick["id"], "developer")
        must_paths = [item["path"] for item in context["must_read"]]
        self.assertEqual(must_paths, [
            ".harness/project.md", f"{base}/brief.md",
            ".harness/roles/developer.md",
        ])
        self.assertNotIn(".harness/CONTRACT.md", must_paths)
        self.assertNotIn(f".harness/workflows/{QUICK}.md", must_paths)
        self.assertNotIn(f"{base}/task.json", must_paths)
        self.assertNotIn(f"{base}/context.md", must_paths)
        self.assertFalse(any("/standards/" in path for path in must_paths))
        self.assertEqual(context["standards"]["must_read"], [])
        self.assertEqual(context["standards"]["packs"], [])
        optional = context["optional_read"]
        for expected in (".harness/CONTRACT.md", ".harness/profile.json",
                         ".harness/config.json", f"{base}/context.md",
                         f".harness/workflows/{QUICK}.md"):
            self.assertIn(expected, optional)
        # Workflow steps and context policy are embedded in brief.md instead.
        brief_text = (self.root / base / "brief.md").read_text(encoding="utf-8")
        self.assertIn("Starlink 快速编码", brief_text)
        self.assertIn("## 上下文策略", brief_text)
        self.assertFalse(any("roles/index.json" in path or "README" in path or path.endswith("trae.md")
                             for path in optional))
        self.assertEqual(context["pending_evidence"], [])
        self.assertNotIn("review_required", context)
        self.assertNotIn("subtasks", context)
        self.assertLess(context["read_chars"], 5000)

    def test_complex_context_reads_contract_plan_and_role_standards(self):
        task = new_task(self.root, COMPLEX, "重构状态机", acceptance=["兼容旧数据"])
        base = f".harness/tasks/{task['id']}"
        context = task_context(self.root, task["id"], "architect")
        must_paths = [item["path"] for item in context["must_read"]]
        for expected in (".harness/CONTRACT.md", ".harness/project.md", f"{base}/brief.md",
                         f"{base}/plan.md", f"{base}/context.md",
                         ".harness/roles/architect.md"):
            self.assertIn(expected, must_paths)
        self.assertNotIn(f".harness/workflows/{COMPLEX}.md", must_paths)
        self.assertIn(f".harness/workflows/{COMPLEX}.md", context["optional_read"])
        self.assertNotIn(f".harness/skills/{COMPLEX}/SKILL.md", must_paths)
        self.assertFalse((self.root / f".harness/skills/{COMPLEX}/SKILL.md").exists())
        standard_names = {item["path"].split("/")[-1] for item in context["standards"]["must_read"]}
        self.assertEqual(standard_names, {
            "general-principles-standard.md", "domain-design-standard.md",
        })
        optional_standards = {item["path"].split("/")[-1]
                              for item in context["standards"]["optional_read"]}
        self.assertIn("data-design-standard.md", optional_standards)
        self.assertIn("README.md", optional_standards)
        optional = context["optional_read"]
        self.assertIn(".harness/profile.json", optional)
        self.assertIn(".harness/config.json", optional)
        self.assertFalse(any("roles/index.json" in path or path.endswith("trae.md")
                             for path in optional))
        self.assertEqual(set(context["pending_evidence"]),
                         {"requirements", "architecture", "risks", "verification"})
        self.assertNotIn("review_required", context)
        self.assertNotIn("subtasks", context)

    def test_role_specific_standards_tiering(self):
        task = new_task(self.root, COMPLEX, "角色规范", acceptance=["ok"])
        backend = task_context(self.root, task["id"], "backend")
        must = {item["path"].split("/")[-1] for item in backend["standards"]["must_read"]}
        optional = {item["path"].split("/")[-1]
                    for item in backend["standards"]["optional_read"]}
        self.assertEqual(must, {"general-principles-standard.md",
                                "data-design-standard.md"})
        self.assertNotIn("java-coding-standard.md", must)
        self.assertIn("java-coding-standard.md", optional)
        self.assertIn("system-quality-standard.md", optional)

        frontend = task_context(self.root, task["id"], "frontend")
        frontend_must = {item["path"].split("/")[-1]
                         for item in frontend["standards"]["must_read"]}
        self.assertEqual(frontend_must, {"general-principles-standard.md"})
        frontend_optional = {item["path"].split("/")[-1]
                             for item in frontend["standards"]["optional_read"]}
        self.assertIn("data-design-standard.md", frontend_optional)
        self.assertIn("system-quality-standard.md", frontend_optional)

        developer = task_context(self.root, task["id"], "developer")
        dev_must = {item["path"].split("/")[-1] for item in developer["standards"]["must_read"]}
        self.assertEqual(dev_must, {"general-principles-standard.md"})
        dev_optional = {item["path"].split("/")[-1]
                        for item in developer["standards"]["optional_read"]}
        self.assertIn("java-coding-standard.md", dev_optional)
        self.assertIn("data-design-standard.md", dev_optional)
        self.assertIn("system-quality-standard.md", dev_optional)

    def test_steps_are_bound_to_roles_and_filtered(self):
        workflows = load_catalog(self.root)["workflows"]
        for workflow_id in (QUICK, COMPLEX, "research"):
            workflow = workflows[workflow_id]
            roles = set(workflow["roles"])
            covered = set()
            for step in workflow["steps"]:
                self.assertTrue(step.get("roles"), f"{workflow_id}/{step['id']}")
                self.assertTrue(set(step["roles"]) <= roles, workflow_id)
                covered.update(step["roles"])
            self.assertEqual(covered, roles, workflow_id)

        quick = new_task(self.root, QUICK, "角色过滤", acceptance=["ok"])
        developer = task_context(self.root, quick["id"], "developer")
        self.assertEqual([s["id"] for s in developer["steps"]],
                         ["scope", "implement", "verify-deliver"])
        qa = task_context(self.root, quick["id"], "qa")
        self.assertEqual([s["id"] for s in qa["steps"]], ["verify-deliver"])
        self.assertEqual(qa["steps_total"], 3)
        self.assertNotIn("defaulted", developer["role"])

        complex_task = new_task(self.root, COMPLEX, "复杂角色", acceptance=["ok"])
        architect = task_context(self.root, complex_task["id"], "architect")
        self.assertEqual([s["id"] for s in architect["steps"]], ["requirements", "architecture"])
        reviewer = task_context(self.root, complex_task["id"], "reviewer")
        self.assertEqual([s["id"] for s in reviewer["steps"]], ["review"])
        self.assertTrue(all("roles" in step for step in architect["steps"]))

        architecture_step = next(step for step in workflows[COMPLEX]["steps"]
                                 if step["id"] == "architecture")
        self.assertFalse(architecture_step.get("uses"))

        # A catalog role that does not participate in this workflow fails loudly.
        with self.assertRaisesRegex(HarnessError, "不参与工作流"):
            task_context(self.root, quick["id"], "frontend")
        with self.assertRaisesRegex(HarnessError, "未知角色"):
            task_context(self.root, quick["id"], "not-a-role")

    def test_task_context_defaults_to_lead_and_research_falls_back_to_first_role(self):
        quick = new_task(self.root, QUICK, "默认角色", acceptance=["ok"])
        context = task_context(self.root, quick["id"])
        self.assertEqual(context["role"], {"id": "lead", "defaulted": True})
        self.assertIn(".harness/roles/lead.md", [item["path"] for item in context["must_read"]])
        self.assertEqual([s["id"] for s in context["steps"]],
                         ["scope", "implement", "verify-deliver"])

        research = new_task(self.root, "research", "默认首个角色", acceptance=["ok"])
        research_context = task_context(self.root, research["id"])
        # research declares no lead role: its first declared role is used.
        self.assertEqual(research_context["role"], {"id": "product", "defaulted": True})
        self.assertIn(".harness/roles/product.md",
                      [item["path"] for item in research_context["must_read"]])

    def test_custom_standard_pack_routes_through_custom_workflow(self):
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
        enterprise_must = {item["path"].split("/")[-1]
                           for item in payment_context["standards"]["must_read"]
                           if item["pack"] == "enterprise-harness"}
        self.assertIn("data-design-standard.md", enterprise_must)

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

    def test_command_texts_match_workflow_requirements(self):
        quick_command = task_command_text(QUICK, "opencode")
        self.assertNotIn("task evidence", quick_command)
        self.assertNotIn("required_evidence", quick_command)
        self.assertNotIn("review-required", quick_command)
        self.assertNotIn("独立审查", quick_command)
        self.assertIn("task reclassify", quick_command)
        self.assertIn(f"task new {QUICK}", quick_command)
        self.assertIn("task context", quick_command)
        self.assertIn(f".harness/workflows/{QUICK}.md", quick_command)
        self.assertNotIn(".harness/CONTRACT.md` 和 `.harness/workflows/index.json", quick_command)

        complex_command = task_command_text(COMPLEX, "opencode")
        self.assertNotIn("task delegate", complex_command)
        self.assertNotIn("review-required", complex_command)
        self.assertNotIn("collect", complex_command)
        self.assertIn("task evidence", complex_command)
        for key in ("requirements", "architecture", "risks", "verification"):
            self.assertIn(key, complex_command)
        self.assertNotIn("SKILL.md", complex_command)
        self.assertIn(f"task new {COMPLEX}", complex_command)

        research_command = task_command_text("research", "opencode")
        self.assertIn(".harness/workflows/research.md", research_command)
        self.assertIn("task new research", research_command)
        self.assertNotIn("starlink-task-complex", research_command)

        catalog = load_catalog(self.root)["workflows"]
        self.assertNotIn("plan.md", catalog[QUICK]["required_artifacts"])
        self.assertIn("plan.md", catalog[COMPLEX]["required_artifacts"])
        self.assertIn("通用约束见 `.harness/CONTRACT.md`", workflow_text(COMPLEX))

    def test_complex_finish_requires_recorded_evidence(self):
        task = new_task(self.root, COMPLEX, "重构状态机", task_id="complex",
                        acceptance=["兼容旧数据"])
        (self.root / task_path("complex", "plan.md")).write_text(
            "# 计划\n\n- 状态机迁移到新实现并兼容旧数据\n", encoding="utf-8")
        approve_plan(self.root, "complex", "测试用户")
        self.assertTrue(check(self.root, "complex")["passed"])
        with self.assertRaisesRegex(HarnessError, "requirements"):
            finish(self.root, "complex", "已交付")
        for key in ("requirements", "architecture", "risks", "verification"):
            record_evidence(self.root, "complex", key, f"{key} verified", "plan.md")
        self.assertEqual(finish(self.root, "complex", "已交付")["status"], "done")

    def test_quick_finish_needs_no_evidence_or_plan(self):
        new_task(self.root, QUICK, "小改动", task_id="tiny", acceptance=["ok"])
        self.assertFalse((self.root / task_path("tiny", "plan.md")).exists())
        self.assertTrue(check(self.root, "tiny")["passed"])
        self.assertEqual(finish(self.root, "tiny", "小改动完成")["status"], "done")

    def test_reclassify_updates_policy_and_invalidates_prior_check(self):
        new_task(self.root, QUICK, "范围扩大", task_id="upgrade", acceptance=["ok"])
        self.assertTrue(check(self.root, "upgrade")["passed"])
        result = reclassify(self.root, "upgrade", COMPLEX, "发现需要跨模块拆分")
        self.assertEqual(result["from"], QUICK)
        self.assertEqual(result["to"], COMPLEX)
        reloaded = load_task(self.root, "upgrade")
        self.assertEqual(reloaded["workflow"]["id"], COMPLEX)
        self.assertEqual(reloaded["kind"], COMPLEX)
        self.assertIsNone(reloaded["last_check"])
        self.assertEqual(reloaded["status"], "in_progress")
        self.assertIn("工作流重新分类", (self.root / task_path("upgrade", "context.md")).read_text())
        context = task_context(self.root, "upgrade", "architect")
        self.assertEqual(context["workflow"]["id"], COMPLEX)
        self.assertEqual(set(context["pending_evidence"]),
                         {"requirements", "architecture", "risks", "verification"})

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
        new_task(self.root, QUICK, "loop feedback", task_id="loopctx", acceptance=["ok"])
        self.assertFalse(check(self.root, "loopctx")["passed"])
        result = loop(self.root, "loopctx", [sys.executable, "-c", "pass"], rounds=1)
        run_id = result["rounds"][0]["run"]
        prompt = (self.root / task_path("loopctx", f"runs/{run_id}/prompt.md")).read_text()
        self.assertIn("FAIL_MARKER", prompt)
        self.assertNotIn("PASS_LOGDATA", prompt)
        self.assertLess(len(prompt), 9000)


if __name__ == "__main__":
    unittest.main()
