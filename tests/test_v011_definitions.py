"""Tests for v0.11 ownership layers and extensible role/workflow definitions."""
import json
from pathlib import Path
import tempfile
import unittest

from harnesskit.definitions import load_catalog, normalize_references
from harnesskit.install import doctor, install
from harnesskit.storage import HarnessError, read_json
from harnesskit.tasks import new_task, task_context


def write_package(root: Path):
    (root / "package.json").write_text(json.dumps({
        "name": "definition-fixture", "scripts": {"build": "vite build"},
    }), encoding="utf-8")


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


class DefinitionLayerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        write_package(self.root)
        install(self.root, ["opencode"])

    def test_manifest_tiers_and_core_drift_are_restored(self):
        manifest = read_json(self.root, ".harness/manifest.json")
        self.assertEqual(manifest["files"][".harness/roles/lead.md"]["tier"], "default")
        self.assertEqual(manifest["files"][".harness/runtime/harnesskit/install.py"]["tier"], "core")

        runtime = self.root / ".harness/runtime/harnesskit/install.py"
        original = runtime.read_text(encoding="utf-8")
        runtime.write_text(original + "\n# local drift\n", encoding="utf-8")
        result = install(self.root, None, upgrade=True)
        self.assertIn(".harness/runtime/harnesskit/install.py", result["core_files_restored"])
        self.assertEqual(runtime.read_text(encoding="utf-8"), original)

        default_role = self.root / ".harness/roles/lead.md"
        default_role.write_text(default_role.read_text(encoding="utf-8") + "\nlocal edit\n", encoding="utf-8")
        with self.assertRaises(HarnessError):
            install(self.root, None, upgrade=True)

    def test_custom_role_and_workflow_are_indexed_and_usable(self):
        write_json(self.root / ".harness/custom/roles/security-reviewer.json", {
            "title": "安全审查",
            "description": "从权限、机密性和攻击面审查变更。",
            "instructions": "检查敏感数据与权限，逐条写出证据。",
        })
        write_json(self.root / ".harness/custom/workflows/security-review.json", {
            "title": "安全审查流程",
            "roles": ["lead", "security-reviewer", "reviewer"],
            "deliverables": ["安全审查结论"],
            "steps": [
                {"title": "确认范围", "roles": ["lead"]},
                {"title": "执行安全检查", "roles": ["security-reviewer"],
                 "uses": [{"type": "skill", "target": "security-review"}]},
                {"title": "独立复核", "roles": ["reviewer"], "uses": ["mcp:security-scanner"]},
            ],
        })
        catalog = load_catalog(self.root)
        self.assertEqual(catalog["issues"], [])
        result = install(self.root, None, upgrade=True)
        self.assertEqual(result["customization"]["roles"], 1)
        self.assertEqual(result["customization"]["workflows"], 1)

        catalog = load_catalog(self.root)
        self.assertFalse((self.root / ".harness/roles/index.json").exists())
        role = catalog["roles"]["security-reviewer"]
        self.assertEqual(role["origin"], "custom")
        self.assertEqual(role["prompt"], ".harness/custom/roles/security-reviewer.json")
        self.assertIn("security-reviewer", catalog["workflows"]["security-review"]["roles"])
        steps = catalog["workflows"]["security-review"]["steps"]
        self.assertEqual(steps[1]["uses"][0], {"type": "skill", "target": "security-review"})
        self.assertEqual(steps[2]["uses"][0]["target"], "security-scanner")
        self.assertEqual(catalog["workflows"]["starlink-task-quick"]["steps"][0]["id"], "scope")
        summary = read_json(self.root, ".harness/workflows/index.json")["workflows"]
        self.assertEqual(summary["security-review"]["roles"],
                         ["lead", "security-reviewer", "reviewer"])
        self.assertNotIn("steps", summary["security-review"])

        task = new_task(self.root, "security-review", "security audit", "sec-1", acceptance=["ok"])
        self.assertEqual(task["workflow"]["id"], "security-review")
        brief = (self.root / ".harness/tasks/sec-1/brief.md").read_text(encoding="utf-8")
        self.assertIn("skill:security-review", brief)
        self.assertIn("mcp:security-scanner", brief)
        self.assertIn("声明，不是自动执行", brief)

        context = task_context(self.root, "sec-1", "security-reviewer")
        self.assertIn(".harness/custom/roles/security-reviewer.json",
                      [item["path"] for item in context["must_read"]])
        self.assertIn("检查敏感数据与权限",
                      (self.root / ".harness/custom/roles/security-reviewer.json").read_text(encoding="utf-8"))
        self.assertEqual(doctor(self.root)["definitions"]["roles"]["security-reviewer"], "custom")

    def test_same_id_custom_requires_explicit_override_and_collision_blocks_upgrade(self):
        path = self.root / ".harness/custom/roles/lead.json"
        write_json(path, {
            "title": "我的负责人", "description": "自定义负责人。",
            "instructions": "用自己的方式负责交付。",
        })
        catalog = load_catalog(self.root)
        self.assertTrue(any(item["code"] == "id-collision" for item in catalog["issues"]))
        with self.assertRaises(HarnessError):
            install(self.root, None, upgrade=True)

        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["overrides"] = "lead"
        write_json(path, payload)
        result = install(self.root, None, upgrade=True)
        self.assertEqual(result["customization"]["roles"], 1)
        role = load_catalog(self.root)["roles"]["lead"]
        self.assertEqual(role["origin"], "custom")
        self.assertEqual(role["overrides"], "lead")
        self.assertEqual(role["title"], "我的负责人")

    def test_reference_shape_is_validated_without_closing_type_namespace(self):
        self.assertEqual(normalize_references(["skill:audit"]), [{"type": "skill", "target": "audit"}])
        self.assertEqual(normalize_references([{"type": "future-kind", "target": "x"}])[0]["type"], "future-kind")
        with self.assertRaises(HarnessError):
            normalize_references([{"type": "skill"}])
        with self.assertRaises(HarnessError):
            normalize_references(["no-colon"])


if __name__ == "__main__":
    unittest.main()
