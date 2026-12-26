"""Fixes from the 2026-12 OpenCode end-to-end run (branch, lock, fingerprint, entry)."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from harnesskit.install import install
from harnesskit.storage import HarnessError, atomic, encoded, read_json, read_bytes
from harnesskit.tasks import (
    check, current_branch, evidence_fingerprint, finish, load_task, new_task, task_context,
    task_path,
)
from harnesskit.templates import CONTRACT, entry_block, task_command_text

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"


class HarnessFixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))

    # --- branch detection -------------------------------------------------
    def test_branch_read_from_git_head_without_git_subprocess(self):
        (self.root / ".git").mkdir()
        (self.root / ".git/HEAD").write_text("ref: refs/heads/Feature/Login-X\n")
        with patch("harnesskit.tasks.subprocess.run", side_effect=AssertionError("git spawned")):
            self.assertEqual(current_branch(self.root), "feature/login-x")

    def test_branch_read_from_worktree_gitdir_file(self):
        real = self.root / "real-gitdir"
        real.mkdir()
        (real / "HEAD").write_text("ref: refs/heads/release/v1.2\n")
        (self.root / ".git").write_text(f"gitdir: {real.name}\n")
        with patch("harnesskit.tasks.subprocess.run", side_effect=AssertionError("git spawned")):
            self.assertEqual(current_branch(self.root), "release/v1-2")

    def test_detached_head_still_falls_back_to_default(self):
        (self.root / ".git").mkdir()
        (self.root / ".git/HEAD").write_text("0123456789abcdef0123456789abcdef01234567\n")
        detached = type("R", (), {"returncode": 1, "stdout": "", "stderr": ""})()
        with patch("harnesskit.tasks.subprocess.run", return_value=detached):
            self.assertEqual(current_branch(self.root), "default")

    # --- lock -------------------------------------------------------------
    def test_lock_error_names_owner_and_retry_hint(self):
        from harnesskit.storage import locked
        with patch("harnesskit.storage.LOCK_WAIT_SECONDS", 0.01):
            with locked(self.root):
                with self.assertRaisesRegex(HarnessError, "pid="):
                    with locked(self.root):
                        pass
        self.assertFalse((self.root / ".harness/.lock").exists())

    # --- fingerprint ------------------------------------------------------
    def test_context_md_notes_do_not_invalidate_check_but_plan_does(self):
        task = new_task(self.root, COMPLEX, "状态机", acceptance=["ok"])
        before = evidence_fingerprint(self.root, load_task(self.root, task["id"]))
        context_md = self.root / task_path(task["id"], "context.md")
        context_md.write_text(context_md.read_text(encoding="utf-8") + "\n后续笔记\n",
                              encoding="utf-8")
        self.assertEqual(
            before, evidence_fingerprint(self.root, load_task(self.root, task["id"])))
        plan_md = self.root / task_path(task["id"], "plan.md")
        plan_md.write_text(plan_md.read_text(encoding="utf-8") + "\n计划变更\n", encoding="utf-8")
        self.assertNotEqual(
            before, evidence_fingerprint(self.root, load_task(self.root, task["id"])))

    # --- finish confirmation ---------------------------------------------
    def test_finish_records_confirmed_by(self):
        new_task(self.root, QUICK, "小改动", task_id="confirm", acceptance=["ok"])
        self.assertTrue(check(self.root, "confirm")["passed"])
        with self.assertRaisesRegex(HarnessError, "confirmed-by"):
            finish(self.root, "confirm", "交付", confirmed_by="  ")
        result = finish(self.root, "confirm", "交付", confirmed_by="张三（负责人）")
        self.assertEqual(result["confirmed_by"], "张三（负责人）")
        delivery = (self.root / task_path("confirm", "delivery.md")).read_text(encoding="utf-8")
        self.assertIn("确认人：张三（负责人）", delivery)

    def test_finish_without_confirmed_by_keeps_previous_delivery_shape(self):
        new_task(self.root, QUICK, "小改动", task_id="plain", acceptance=["ok"])
        self.assertTrue(check(self.root, "plain")["passed"])
        result = finish(self.root, "plain", "交付")
        self.assertNotIn("confirmed_by", result)
        delivery = (self.root / task_path("plain", "delivery.md")).read_text(encoding="utf-8")
        self.assertNotIn("确认人：", delivery)

    # --- context de-duplication ------------------------------------------
    def test_workflow_prompt_is_optional_because_brief_embeds_it(self):
        task = new_task(self.root, QUICK, "小改动", acceptance=["ok"])
        context = task_context(self.root, task["id"], "developer")
        must_paths = [item["path"] for item in context["must_read"]]
        self.assertNotIn(f".harness/workflows/{QUICK}.md", must_paths)
        self.assertIn(f".harness/workflows/{QUICK}.md", context["optional_read"])
        brief = (self.root / task_path(task["id"], "brief.md")).read_text(encoding="utf-8")
        self.assertIn("Starlink 快速编码", brief)

    # --- standards stack routing -----------------------------------------
    def _write_profile(self, languages):
        atomic(self.root, ".harness/profile.json", encoded({
            "schema_version": 1,
            "languages": languages,
            "stacks": [{"id": item.lower(), "name": item} for item in languages],
            "runtime": {"node": ">=20.12", "package_manager": "npm"},
        }))

    def test_generic_standards_remain_for_non_java_project(self):
        self._write_profile(["TypeScript", "JSON", "HTML"])
        task = new_task(self.root, COMPLEX, "任务列表", acceptance=["ok"])
        architect = task_context(self.root, task["id"], "architect")
        names = {item["path"].split("/")[-1] for item in architect["standards"]["must_read"]}
        self.assertIn("general-principles-standard.md", names)
        self.assertIn("domain-design-standard.md", names)
        self.assertNotIn("stack_mismatch", architect["standards"]["packs"][0])

        backend = task_context(self.root, task["id"], "backend")
        backend_must = {item["path"].split("/")[-1] for item in backend["standards"]["must_read"]}
        self.assertIn("general-principles-standard.md", backend_must)
        self.assertIn("data-design-standard.md", backend_must)
        java_doc = next(item for item in backend["standards"]["optional_read"]
                        if item["path"].endswith("java-coding-standard.md"))
        mismatch = java_doc["stack_mismatch"]
        self.assertEqual(mismatch["languages"], ["java"])
        self.assertEqual(mismatch["frameworks"], ["spring boot"])
        self.assertIn("TypeScript", mismatch["project"])
        self.assertNotIn("package_manager", mismatch["project"])
        quality = next(item for item in backend["standards"]["optional_read"]
                       if item["path"].endswith("system-quality-standard.md"))
        self.assertNotIn("stack_mismatch", quality)
        self.assertFalse(any("/standards/" in item["path"]
                             for item in backend["standards"]["optional_read"]
                             if item.get("downgraded")))

    def test_standards_must_read_kept_for_matching_java_stack(self):
        self._write_profile(["Java"])
        task = new_task(self.root, COMPLEX, "任务列表", acceptance=["ok"])
        context = task_context(self.root, task["id"], "architect")
        self.assertNotIn("stack_mismatch", context["standards"]["packs"][0])
        names = {item["path"].split("/")[-1] for item in context["standards"]["must_read"]}
        self.assertIn("domain-design-standard.md", names)
        self.assertIn("general-principles-standard.md", names)
        backend = task_context(self.root, task["id"], "backend")
        java_doc = next(item for item in backend["standards"]["optional_read"]
                        if item["path"].endswith("java-coding-standard.md"))
        self.assertNotIn("stack_mismatch", java_doc)

    # --- runtime hygiene / entry texts -----------------------------------
    def test_gitignore_and_run_py_prevent_bytecode_in_project(self):
        gitignore = read_bytes(self.root, ".harness/.gitignore").decode()
        self.assertIn("__pycache__/", gitignore)
        self.assertIn("*.pyc", gitignore)
        run_py = read_bytes(self.root, ".harness/run.py").decode()
        self.assertIn("sys.dont_write_bytecode = True", run_py)

    def test_upgrade_appends_bytecode_ignores_to_existing_gitignore(self):
        with tempfile.TemporaryDirectory() as other:
            root = Path(other)
            install(root, ["opencode"])
            atomic(root, ".harness/.gitignore",
                   b"# Local-only harness state (snapshots may contain raw file contents).\n"
                   b"backups/\n.lock/\n")
            install(root, None, upgrade=True)
            text = read_bytes(root, ".harness/.gitignore").decode()
            self.assertEqual(text.count("backups/"), 1)
            self.assertIn("__pycache__/", text)
            self.assertIn("*.pyc", text)

    def test_entry_texts_cover_unexpanded_commands_and_confirmation(self):
        block = entry_block()
        self.assertIn("opencode run", block)
        self.assertIn("/starlink-task-quick", block)
        self.assertIn(".opencode/commands/<name>.md", block)
        self.assertIn("斜杠命令", CONTRACT)
        self.assertIn("--confirmed-by", CONTRACT)
        for kind in (QUICK, COMPLEX):
            command = task_command_text(kind, "opencode")
            self.assertIn("--confirmed-by", command)
            self.assertIn("auto:<模型>", command)


if __name__ == "__main__":
    unittest.main()
