"""v1.6 standards cleanup and quick/complex mode labels on steps."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.install import install
from harnesskit.standards import CATALOG_PATH
from harnesskit.tasks import new_task, task_context
from harnesskit.templates import task_command_text, workflow_text

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"
REMOVED = (
    "conceptual-design-standard.md",
    "architecture-standard.md",
    "tech-stack-standard.md",
    "api-design-standard.md",
    "ui-design-standard.md",
    "ui-structure-reference.md",
    "unit-test-standard.md",
    "project-init-standard.md",
)
KEPT = (
    "README.md",
    "general-principles-standard.md",
    "prd-standard.md",
    "requirement-iteration-standard.md",
    "domain-design-standard.md",
    "data-design-standard.md",
    "system-quality-standard.md",
    "java-coding-standard.md",
)


class StandardsAndModeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg_path = self.root / ".harness/config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")

    def test_customized_standards_removed_and_catalog_consistent(self):
        rules = self.root / ".harness/standards/enterprise-harness/design-rules"
        for name in REMOVED:
            self.assertFalse((rules / name).exists(), name)
        for name in KEPT:
            self.assertTrue((rules / name).exists(), name)
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        pack = catalog["packs"]["enterprise-harness"]
        base = self.root / ".harness/standards/enterprise-harness"
        for rel in pack["documents"]:
            self.assertTrue((base / rel).exists(), rel)
        for workflow in pack["workflows"].values():
            for name in workflow.get("must_read", []) + workflow.get("optional", []):
                self.assertTrue((base / name).exists(), name)
        for role in pack["roles"].values():
            for name in role.get("must_read", []) + role.get("optional", []):
                self.assertTrue((base / name).exists(), name)
        text = (rules / "general-principles-standard.md").read_text(encoding="utf-8")
        self.assertNotIn("conceptual-design-standard.md", text)
        self.assertNotIn("aPaaS", text)

    def test_mode_labels_in_workflow_and_command_text(self):
        quick_workflow = workflow_text(QUICK)
        self.assertIn("1. [quick] ", quick_workflow)
        complex_workflow = workflow_text(COMPLEX)
        self.assertIn("1. [complex] ", complex_workflow)
        self.assertIn("4. [complex] 向用户提交开发方案与计划", complex_workflow)
        self.assertIn("1. [research] ", workflow_text("research"))

        quick_command = task_command_text(QUICK, "opencode")
        self.assertIn("1. [quick] ", quick_command)
        self.assertIn("5. [quick] ", quick_command)
        complex_command = task_command_text(COMPLEX, "opencode")
        self.assertIn("1. [complex] ", complex_command)
        self.assertIn("4. [complex] ", complex_command)
        self.assertIn("9. [complex] ", complex_command)
        self.assertIn("1. [research] ", task_command_text("research", "opencode"))

        installed = (self.root / ".opencode/commands/starlink-task-quick.md").read_text(encoding="utf-8")
        self.assertIn("1. [quick] ", installed)
        installed_complex = (self.root / ".opencode/commands/starlink-task-complex.md").read_text(encoding="utf-8")
        self.assertIn("4. [complex] ", installed_complex)

    def test_task_context_and_brief_expose_mode(self):
        quick = new_task(self.root, QUICK, "快速任务", acceptance=["ok"])
        quick_context = task_context(self.root, quick["id"], "lead")
        self.assertEqual(quick_context["workflow"]["mode"], "quick")
        self.assertTrue(quick_context["steps"])
        self.assertTrue(all(step["mode"] == "quick" for step in quick_context["steps"]))
        brief = (self.root / f".harness/tasks/{quick['id']}/brief.md").read_text(encoding="utf-8")
        self.assertIn("1. [quick] ", brief)

        complex_task = new_task(self.root, COMPLEX, "复杂任务", acceptance=["ok"])
        complex_context = task_context(self.root, complex_task["id"], "lead")
        self.assertEqual(complex_context["workflow"]["mode"], "complex")
        self.assertTrue(all(step["mode"] == "complex" for step in complex_context["steps"]))
        complex_brief = (self.root / f".harness/tasks/{complex_task['id']}/brief.md").read_text(encoding="utf-8")
        self.assertIn("1. [complex] ", complex_brief)


if __name__ == "__main__":
    unittest.main()
