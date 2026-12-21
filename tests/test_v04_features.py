"""Tests for the v0.4 additive harness shell features."""
from pathlib import Path
import json
import tempfile
import unittest

from harnesskit import SCHEMA_VERSION, __version__
from harnesskit.analysis import build_analysis, run_analyze
from harnesskit.cli import restore
from harnesskit.install import _LEGACY_OPENCODE_CONFIG, doctor, install
from harnesskit.storage import HarnessError, encoded, read_json
from harnesskit.storage import atomic, digest
from harnesskit.tasks import (
    build_task_index, check, collect, delegate, finish, load_task, new_task,
    next_task, review_subtask,
)
from harnesskit.templates import WORKFLOWS


def write_package(root: Path, scripts=None, deps=None, package_manager="pnpm@10.34.5"):
    payload = {
        "name": "fixture-app",
        "version": "1.2.3",
        "license": "MIT",
        "packageManager": package_manager,
        "engines": {"node": "^24.0.0"},
        "scripts": scripts or {},
        "devDependencies": deps or {"vue": "^3.5.0", "vite": "^8.0.0", "typescript": "^6.0.0"},
    }
    (root / "package.json").write_text(json.dumps(payload), encoding="utf-8")


class V04FeatureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_init_adds_analysis_registries_without_builtins(self):
        write_package(self.root, {
            "type-check": "vue-tsc --noEmit",
            "lint": "eslint . --fix",
            "lint:check": "eslint .",
            "format:check": "prettier --check .",
            "build": "vite build",
        })
        result = install(self.root, ["opencode"])
        self.assertTrue(result["changed"])
        for name in (
            ".harness/profile.json",
            ".harness/analysis/overview.md",
            ".harness/analysis/index.json",
            ".harness/roles/index.json",
            ".harness/workflows/index.json",
            ".harness/tasks/index.json",
            ".harness/logs/events.jsonl",
            ".harness/standards/enterprise-harness/INDEX.md",
            ".harness/standards/enterprise-harness/PROVENANCE.md",
            ".harness/standards/enterprise-harness/design-rules/general-principles-standard.md",
            ".harness/prompts/shared/evidence.md",
        ):
            self.assertTrue((self.root / name).exists(), name)
        for name in (
            ".opencode/skills",
            ".harness/skills",
            ".harness/mcp",
            ".harness/wiki",
            ".harness/extensions",
            ".harness/memory",
            ".harness/standards/index.json",
            ".harness/standards/enterprise-harness/context-map.json",
            ".harness/standards/enterprise-harness/hooks",
            ".harness/standards/enterprise-harness/gates",
            ".opencode/opencode.jsonc",
        ):
            self.assertFalse((self.root / name).exists(), name)
        self.assertTrue(all(path.suffix == ".md" for path in (self.root / ".harness/standards").rglob("*") if path.is_file()))

        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["project"]["name"], "fixture-app")
        self.assertEqual(profile["runtime"]["package_manager"], "pnpm@10.34.5")
        self.assertIn("vue", {s["id"] for s in profile["stacks"]})
        gate_names = [g["name"] for g in profile["gates"]]
        self.assertIn("typecheck", gate_names)
        self.assertIn("build", gate_names)
        self.assertIn("lint", gate_names)
        # The destructive `lint` script is not used, but lint:check is.
        self.assertIn("lint:check", json.dumps(profile["gates"]))
        self.assertNotIn("eslint . --fix", json.dumps(profile["gates"]))
        self.assertTrue(any(r["kind"] == "mutating-script" for r in profile["risks"]))

        cfg = read_json(self.root, ".harness/config.json")
        self.assertEqual(cfg["gates"], profile["gates"])

        roles = read_json(self.root, ".harness/roles/index.json")
        self.assertEqual(roles["roles"]["frontend"]["prompt"], ".harness/roles/frontend.md")
        self.assertIn("architecture", roles["roles"]["frontend"]["context_topics"])
        workflows = read_json(self.root, ".harness/workflows/index.json")
        self.assertEqual(set(workflows["workflows"]), set(WORKFLOWS))
        self.assertTrue(all("allowed" in w["subagent_policy"] for w in workflows["workflows"].values()))

        report = doctor(self.root)
        self.assertIn("analysis", report)
        self.assertNotIn("skills", report)
        self.assertNotIn("mcp_config_present", report)

    def test_analyze_refresh_preserves_notes_and_updates_analysis(self):
        write_package(self.root, {"build": "vite build"})
        install(self.root, ["opencode"])
        notes = self.root / ".harness/analysis/notes.md"
        notes.write_text("团队确认：这里只写人工确认信息", encoding="utf-8")
        before = read_json(self.root, ".harness/profile.json")
        self.assertIn("missing-test", {g["kind"] for g in before["gaps"]})

        write_package(self.root, {"build": "vite build", "test": "vitest run"})
        result = run_analyze(self.root, refresh=True)
        self.assertTrue(result["changed"])
        after = read_json(self.root, ".harness/profile.json")
        self.assertNotIn("missing-test", {g["kind"] for g in after["gaps"]})
        self.assertEqual(notes.read_text(encoding="utf-8"), "团队确认：这里只写人工确认信息")

        # project.md: generated summary refreshes while the manual appendix survives.
        project_path = self.root / ".harness/project.md"
        project_text = project_path.read_text(encoding="utf-8")
        self.assertIn(after["input_digest"], project_text)
        project_path.write_text(project_text.replace("- 其它：", "- 其它：keep-me"), encoding="utf-8")
        write_package(self.root, {"build": "vite build", "test": "vitest run"})
        run_analyze(self.root, refresh=True)
        after2 = read_json(self.root, ".harness/profile.json")
        project_text = project_path.read_text(encoding="utf-8")
        self.assertIn(after2["input_digest"], project_text)
        self.assertIn("keep-me", project_text)

    def test_task_index_dependencies_next_and_events(self):
        install(self.root, ["opencode"])
        new_task(self.root, "quick", "first", "first")
        new_task(self.root, "quick", "second", "second", depends_on=["first"])
        index = read_json(self.root, ".harness/tasks/index.json")
        by_id = {t["id"]: t for t in index["tasks"]}
        self.assertEqual(by_id["second"]["depends_on"], ["first"])
        self.assertEqual(next_task(self.root)["next"]["id"], "first")
        self.assertEqual(next_task(self.root)["blocked"][0]["id"], "second")

        # load_task must still read the pre-existing v0.3 fields; new fields are optional.
        task = load_task(self.root, "first")
        self.assertEqual(task["kind"], "quick")
        self.assertEqual(task["workflow"]["id"], "quick")
        events = (self.root / ".harness/logs/events.jsonl").read_text(encoding="utf-8")
        self.assertIn("task.created", events)

    def test_subtask_review_is_required_only_when_requested(self):
        install(self.root, ["opencode"])
        new_task(self.root, "complex", "complex task", "complex")
        child = delegate(self.root, "complex", "backend", "实现", "src/api.py", [], review_required=True)
        result_path = self.root / ".harness/tasks/complex" / f"subtasks/{child['id']}/result.md"
        result_path.write_text("done", encoding="utf-8")
        with self.assertRaises(HarnessError):
            collect(self.root, "complex", child["id"])
        review_subtask(self.root, "complex", child["id"], "reviewed by fresh reviewer")
        collected = collect(self.root, "complex", child["id"])
        self.assertEqual(collected["status"], "collected")
        self.assertIn("review_hash", collected)
        self.assertTrue((result_path.parent / "review.md").exists())

    def test_install_is_idempotent_after_new_scaffold(self):
        write_package(self.root, {"build": "vite build"})
        install(self.root, ["opencode"])
        self.assertEqual(install(self.root, None, upgrade=True)["changed"], [])

    def test_upgrade_retires_old_builtin_skills_and_mcp_files(self):
        write_package(self.root, {"build": "vite build"})
        install(self.root, ["opencode"])
        # Simulate files that older v0.4–v0.6 installs created.
        skill = self.root / ".opencode/skills/harness-old/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("old builtin", encoding="utf-8")
        runtime = self.root / ".harness/runtime/harnesskit/mcp_server.py"
        runtime.write_text("# old builtin mcp", encoding="utf-8")
        config = self.root / ".opencode/opencode.jsonc"
        config.write_text(json.dumps(_LEGACY_OPENCODE_CONFIG), encoding="utf-8")
        skills_index = self.root / ".harness/skills/index.json"
        skills_index.parent.mkdir()
        skills_index.write_text(json.dumps({"schema_version": 1, "skills": [
            {"id": "harness-old", "source": "builtin", "path": ".opencode/skills/harness-old/SKILL.md"}
        ]}), encoding="utf-8")
        mcp_index = self.root / ".harness/mcp/index.json"
        mcp_index.parent.mkdir()
        mcp_index.write_text(json.dumps({"schema_version": 1, "servers": {
            "harness": {"source": "builtin"}
        }}), encoding="utf-8")
        # These two legacy files were recorded in the old manifest.
        manifest_value = read_json(self.root, ".harness/manifest.json")
        for path in (skill, runtime):
            relative = path.relative_to(self.root).as_posix()
            manifest_value["files"][relative] = {
                "kind": "file", "sha256": digest(path.read_bytes()),
            }
        atomic(self.root, ".harness/manifest.json", encoded(manifest_value))

        result = install(self.root, None, upgrade=True)
        self.assertTrue(any("harness-old" in p for p in result["removed"]))
        self.assertFalse(skill.exists())
        self.assertFalse(runtime.exists())
        self.assertFalse(config.exists())
        self.assertFalse(skills_index.exists())
        self.assertFalse(mcp_index.exists())
        restore(self.root, result["backup_id"])
        self.assertTrue(skill.exists())


if __name__ == "__main__":
    unittest.main()
