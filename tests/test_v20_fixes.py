"""Fixes from the 1.6.0 execution analysis (confirmation, gates, stack, saves)."""
from pathlib import Path
import tempfile
import unittest

from harnesskit.install import install
from harnesskit.storage import atomic, encoded
from harnesskit.tasks import new_task, task_context
from harnesskit.templates import (
    CONTRACT, entry_block, task_command_text, update_command_text, workflow_text,
)

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"


class ExecutionFixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])

    def test_prompts_distinguish_confirmations_and_avoid_duplicate_gates(self):
        quick = task_command_text(QUICK, "opencode")
        complex_command = task_command_text(COMPLEX, "opencode")
        for text in (quick, complex_command):
            self.assertIn("不要先手动重复运行同一组 gate", text)
            self.assertIn("非交互运行禁止调用", text)
            self.assertIn("question 等交互提问工具", text)
            self.assertIn("方案确认（`plan_approval.confirmed_by`）不等于业务验收确认", text)
            self.assertIn("auto:<模型>", text)
        self.assertIn("完成后直接运行", quick)
        self.assertIn("直接把方案与确认请求作为回复输出并结束本轮", complex_command)
        self.assertIn("不要先手动重复运行同一组 gate", workflow_text(QUICK))
        self.assertIn("非交互运行禁止调用 question 工具", workflow_text(COMPLEX))
        self.assertIn("不要先手动重复运行同一组 gate", workflow_text(COMPLEX))
        self.assertIn("方案确认与业务验收确认是两个独立门禁", CONTRACT)
        self.assertIn("非交互运行禁止调用", CONTRACT)
        self.assertIn("直接运行 `check`", CONTRACT)
        self.assertIn("方案确认不等于业务验收确认", entry_block())
        self.assertIn("--save-source", update_command_text("opencode"))

    def test_task_context_steps_keep_original_number_and_display(self):
        quick = new_task(self.root, QUICK, "快速任务", acceptance=["ok"])
        quick_context = task_context(self.root, quick["id"], "lead")
        self.assertEqual([step["number"] for step in quick_context["steps"]], [1, 2, 3])
        self.assertTrue(all(step["display"].startswith(f"{step['number']}. [quick] ")
                            for step in quick_context["steps"]))

        complex_task = new_task(self.root, COMPLEX, "复杂任务", acceptance=["ok"])
        lead = task_context(self.root, complex_task["id"], "lead")
        self.assertEqual([step["id"] for step in lead["steps"]],
                         ["requirements", "architecture", "plan-split", "plan-confirm",
                          "implement", "verify", "deliver"])
        self.assertEqual([step["number"] for step in lead["steps"]], [1, 2, 3, 4, 5, 6, 8])
        deliver = lead["steps"][-1]
        self.assertEqual(deliver["display"],
                         "8. [complex] 负责人确认业务验收并完成交付与回滚说明")

    def test_document_level_stack_downgrade_for_custom_pack(self):
        custom = self.root / ".harness/custom/standards/project-java"
        custom.mkdir(parents=True)
        (custom / "INDEX.md").write_text("# Project Java\n", encoding="utf-8")
        (custom / "generic.md").write_text("# Generic\n", encoding="utf-8")
        (custom / "java-only.md").write_text("# Java only\n", encoding="utf-8")
        atomic(self.root, ".harness/custom/standards_catalog.json", encoded({
            "schema_version": 1,
            "packs": {"project-java": {
                "id": "project-java", "title": "Project Java", "entry": "INDEX.md",
                "documents": {
                    "generic.md": {"title": "Generic", "when": "always"},
                    "java-only.md": {"title": "Java only", "when": "java",
                                     "stack": {"languages": ["java"], "frameworks": ["spring boot"]}},
                },
                "workflows": {"java-doc-test": {
                    "must_read": ["generic.md", "java-only.md"], "optional": [],
                }},
                "roles": {"lead": {
                    "must_read": ["generic.md", "java-only.md"], "optional": [],
                }},
            }},
        }))
        atomic(self.root, ".harness/custom/workflows/java-doc-test.json", encoded({
            "title": "Doc test", "roles": ["lead"],
            "steps": [{"title": "Read docs", "roles": ["lead"]}],
            "deliverables": ["Code"],
            "context_policy": {"standard_packs": ["project-java"]},
        }))

        def profile(language):
            atomic(self.root, ".harness/profile.json", encoded({
                "schema_version": 1, "languages": [language],
                "stacks": [{"id": language.lower(), "name": language}],
                "runtime": {"node": ">=20.12", "package_manager": "npm"},
            }))

        profile("TypeScript")
        node_task = new_task(self.root, "java-doc-test", "Node task", acceptance=["ok"])
        node_context = task_context(self.root, node_task["id"], "lead")
        must = {item["path"].split("/")[-1] for item in node_context["standards"]["must_read"]}
        optional = {item["path"].split("/")[-1]: item
                    for item in node_context["standards"]["optional_read"]}
        self.assertEqual(must, {"generic.md"})
        self.assertTrue(optional["java-only.md"].get("downgraded"))
        self.assertEqual(optional["java-only.md"]["stack_mismatch"]["languages"], ["java"])
        self.assertFalse(node_context["standards"]["missing"])

        profile("Java")
        java_task = new_task(self.root, "java-doc-test", "Java task", acceptance=["ok"])
        java_context = task_context(self.root, java_task["id"], "lead")
        java_must = {item["path"].split("/")[-1] for item in java_context["standards"]["must_read"]}
        self.assertEqual(java_must, {"generic.md", "java-only.md"})


if __name__ == "__main__":
    unittest.main()
