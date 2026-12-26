"""Fixes from the second-round audit of the npm 1.4.x flow."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from harnesskit import __version__
from harnesskit.analysis import current_input_digest
from harnesskit.install import doctor, install
from harnesskit.storage import atomic, encoded, read_json
from harnesskit.tasks import check, evidence_fingerprint, load_task, new_task, task_path

QUICK = "starlink-task-quick"


class AuditFixesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_package(self):
        self.write("package.json", json.dumps({
            "name": "fixture", "version": "1.0.0",
            "scripts": {"test": "node -e \"\""},
            "dependencies": {}, "devDependencies": {},
        }))

    def install(self):
        return install(self.root, ["opencode"])

    def use_noop_gate(self):
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{
            "name": "noop", "argv": [sys.executable, "-c", "pass"],
            "stage": "generic", "cwd": ".", "timeout_seconds": 30,
        }]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        analysis = read_json(self.root, ".harness/profile.json")
        analysis["gates"] = cfg["gates"]
        analysis["input_digest"] = current_input_digest(self.root)
        atomic(self.root, ".harness/profile.json", encoded(analysis))

    def test_input_digest_ignores_source_content_but_tracks_manifest_and_files(self):
        self.write_package()
        self.write("src/app.ts", "export const value = 1;\n")
        first = current_input_digest(self.root)
        self.write("src/app.ts", "export const value = 2;\n")
        self.assertEqual(first, current_input_digest(self.root))
        self.write_package()
        payload = json.loads((self.root / "package.json").read_text(encoding="utf-8"))
        payload["scripts"]["lint"] = "eslint ."
        self.write("package.json", json.dumps(payload))
        second = current_input_digest(self.root)
        self.assertNotEqual(first, second)
        self.write("src/extra.ts", "export const extra = true;\n")
        self.assertNotEqual(second, current_input_digest(self.root))

    def test_source_edit_does_not_make_profile_stale(self):
        self.write_package()
        self.write("src/app.ts", "export const value = 1;\n")
        self.install()
        self.write("src/app.ts", "export const value = 2;\n")
        result = doctor(self.root)
        self.assertFalse(result["profile"]["stale"])
        self.assertNotIn("project profile 可能已过期；可运行 analyze --refresh", result["warnings"])

    def test_project_md_digest_line_does_not_invalidate_check_fingerprint(self):
        self.write_package()
        self.install()
        task = new_task(self.root, QUICK, "fingerprint", acceptance=["ok"])
        before = evidence_fingerprint(self.root, load_task(self.root, task["id"]))
        project = self.root / ".harness/project.md"
        text = project.read_text(encoding="utf-8")
        lines = [line for line in text.splitlines(keepends=True)]
        changed = False
        for index, line in enumerate(lines):
            if line.startswith("> 自动快照 `input_digest`："):
                lines[index] = "> 自动快照 `input_digest`：`sha256:changed`。\n"
                changed = True
        self.assertTrue(changed)
        project.write_text("".join(lines), encoding="utf-8")
        self.assertEqual(before, evidence_fingerprint(self.root, load_task(self.root, task["id"])))
        project.write_text("".join(lines) + "\n人工改动\n", encoding="utf-8")
        self.assertNotEqual(before, evidence_fingerprint(self.root, load_task(self.root, task["id"])))

    def test_upgrade_result_reports_from_and_to_versions(self):
        self.write_package()
        self.install()
        major, minor, patch_level = (int(part) for part in __version__.split("."))
        next_version = f"{major}.{minor}.{patch_level + 1}"
        with patch("harnesskit.install.__version__", next_version):
            dry = install(self.root, ["opencode"], upgrade=True, dry_run=True)
            self.assertTrue(dry["ok"])
            self.assertEqual(dry["from_version"], __version__)
            self.assertEqual(dry["to_version"], next_version)
            self.assertEqual(dry["project_version"], next_version)
            applied = install(self.root, ["opencode"], upgrade=True)
            self.assertTrue(applied["ok"])
            self.assertEqual(applied["from_version"], __version__)
            self.assertEqual(applied["to_version"], next_version)

    def test_doctor_hides_gates_unverified_after_passing_check(self):
        self.write_package()
        self.install()
        self.use_noop_gate()
        task = new_task(self.root, QUICK, "verified", acceptance=["ok"])
        report = check(self.root, task["id"])
        self.assertTrue(report["passed"])
        result = doctor(self.root)
        self.assertNotIn("gates-unverified", {gap.get("kind") for gap in result["gaps"]})

    def test_doctor_keeps_gates_unverified_without_passing_check(self):
        self.write_package()
        self.install()
        result = doctor(self.root)
        self.assertIn("gates-unverified", {gap.get("kind") for gap in result["gaps"]})

    def test_user_docs_match_release_version(self):
        repo = Path(__file__).resolve().parents[1]
        readme = (repo / "README.md").read_text(encoding="utf-8")
        installation = (repo / "docs/installation.md").read_text(encoding="utf-8")
        versioning = (repo / "docs/versioning.md").read_text(encoding="utf-8")
        self.assertIn(f"v{__version__}/install.sh", readme)
        self.assertIn(f"当前版本 **{__version__}（正式版）**", readme)
        self.assertIn(f"v{__version__}/install.sh", installation)
        self.assertIn(f"固定版本 v{__version__}", installation)
        self.assertIn(f"当前版本是 {__version__}", versioning)


if __name__ == "__main__":
    unittest.main()
