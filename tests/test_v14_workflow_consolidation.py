"""Legacy workflow ids stay usable and retired workflow entrypoints are cleaned on upgrade."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.definitions import LEGACY_WORKFLOW_ALIASES
from harnesskit.install import block_digest, install
from harnesskit.storage import HarnessError, atomic, digest, encoded, read_json
from harnesskit.tasks import (
    approve_plan, check, finish, new_task, record_evidence, task_context, task_path,
)

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"


class LegacyWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "ok", "argv": [sys.executable, "-c", "print('ok')"],
                         "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))

    def _set_workflow(self, task_id, workflow_id):
        path = self.root / task_path(task_id, "task.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["workflow"] = {"id": workflow_id, "version": 1}
        data["kind"] = workflow_id
        atomic(self.root, task_path(task_id, "task.json"), encoded(data))

    def test_legacy_task_ids_resolve_to_consolidated_workflows(self):
        new_task(self.root, QUICK, "旧 quick 任务", "old-quick", acceptance=["ok"])
        self._set_workflow("old-quick", "quick")
        context = task_context(self.root, "old-quick", "developer")
        self.assertEqual(context["workflow"]["id"], QUICK)
        self.assertEqual(context["workflow"]["legacy_from"], "quick")
        self.assertNotIn("review_required", context)
        self.assertTrue(check(self.root, "old-quick")["passed"])
        self.assertEqual(finish(self.root, "old-quick", "历史任务可交付")["status"], "done")

        # Old quick/bugfix workflows accepted backend/qa; legacy tasks keep working.
        new_task(self.root, QUICK, "旧 bugfix 任务", "old-bugfix", acceptance=["ok"])
        self._set_workflow("old-bugfix", "bugfix")
        bugfix_context = task_context(self.root, "old-bugfix", "backend")
        self.assertEqual(bugfix_context["workflow"]["legacy_from"], "bugfix")
        self.assertEqual(bugfix_context["workflow"]["id"], QUICK)

        new_task(self.root, COMPLEX, "旧复杂任务", "old-complex", acceptance=["ok"])
        self._set_workflow("old-complex", "complex")
        complex_context = task_context(self.root, "old-complex", "architect")
        self.assertEqual(complex_context["workflow"]["id"], COMPLEX)
        self.assertEqual(complex_context["workflow"]["legacy_from"], "complex")
        self.assertNotIn("review_required", complex_context)
        self.assertNotIn("subtasks", complex_context)

    def test_legacy_workflow_ids_cannot_create_new_tasks(self):
        self.assertEqual(set(LEGACY_WORKFLOW_ALIASES),
                         {"quick", "bugfix", "starlink-task", "complex"})
        for old, alias in LEGACY_WORKFLOW_ALIASES.items():
            with self.assertRaisesRegex(HarnessError, f"请改用 {alias}"):
                new_task(self.root, old, "should fail", acceptance=["ok"])

    def test_upgrade_retires_old_entrypoints_but_keeps_modified_files(self):
        root = Path(tempfile.mkdtemp(dir=self.tmp.name))
        install(root, ["opencode"])
        manifest = read_json(root, ".harness/manifest.json")
        retired = {
            ".claude/commands/harness-quick.md": "old quick command",
            ".claude/agents/harness-qa.md": "old claude agent",
            ".opencode/commands/starlink-task.md": "old starlink command",
            ".opencode/agents/harness-lead.md": "old opencode agent",
            ".agents/skills/harness-bugfix/SKILL.md": "old bugfix skill",
            ".harness/skills/starlink-task/SKILL.md": "old skill",
            ".harness/skills/starlink-task-complex/SKILL.md": "old complex skill",
            ".harness/workflows/quick.md": "old workflow",
            ".harness/adapters/trae.md": "old trae adapter",
            ".harness/standards/README.md": "old standards readme",
        }
        for name, text in retired.items():
            atomic(root, name, text.encode())
            manifest["files"][name] = {"kind": "file", "sha256": digest(text.encode()),
                                       "tier": "default"}
        modified = ".opencode/commands/harness-complex.md"
        atomic(root, modified, b"team customized complex command")
        manifest["files"][modified] = {"kind": "file",
                                       "sha256": digest(b"previous generated"),
                                       "tier": "default"}
        atomic(root, ".harness/manifest.json", encoded(manifest))
        atomic(root, ".harness/roles/index.json",
               encoded({"schema_version": 1, "roles": {"lead": {"title": "旧索引"}}}))
        old_template = (
            "# {title}\n\n任务类型：{kind}\n\n## 目标与范围\n\n{title}\n\n"
            "## 验收标准\n\n{acceptance}\n\n## 约束与非目标\n\n- 先读 `.harness/CONTRACT.md`、`.harness/project.md` 和 `.harness/profile.json`。\n"
            "- 只修改任务范围内的文件；不得改 gate 配置绕过检查。\n- 不提交、不部署，除非当前任务明确授权。\n\n## 工作流\n\n{workflow}\n"
        )
        atomic(root, ".harness/prompts/templates/task-brief.md", old_template.encode())
        atomic(root, ".harness/prompts/notes.md", b"team notes")
        old_dir = root / ".agents/skills/harness-bugfix"
        self.assertTrue(old_dir.is_dir())
        claude_block = (
            "# 我的 Claude 规则\n\n保留手写内容\n\n"
            "<!-- ai-harness:begin -->\n## starlink-harness 0.1.0\n\n旧入口\n<!-- ai-harness:end -->\n"
        )
        atomic(root, "CLAUDE.md", claude_block.encode())
        manifest["files"]["CLAUDE.md"] = {"kind": "block", "sha256": block_digest(claude_block),
                                          "tier": "default"}
        atomic(root, ".harness/manifest.json", encoded(manifest))
        atomic(root, ".harness/roles/index.json",
               encoded({"schema_version": 1, "roles": {"lead": {"title": "旧索引"}}}))
        old_template = (
            "# {title}\n\n任务类型：{kind}\n\n## 目标与范围\n\n{title}\n\n"
            "## 验收标准\n\n{acceptance}\n\n## 约束与非目标\n\n- 先读 `.harness/CONTRACT.md`、`.harness/project.md` 和 `.harness/profile.json`。\n"
            "- 只修改任务范围内的文件；不得改 gate 配置绕过检查。\n- 不提交、不部署，除非当前任务明确授权。\n\n## 工作流\n\n{workflow}\n"
        )
        atomic(root, ".harness/prompts/templates/task-brief.md", old_template.encode())
        atomic(root, ".harness/prompts/notes.md", b"team notes")

        preview = install(root, None, upgrade=True, dry_run=True)
        self.assertTrue(all(name in preview["removed"] for name in retired))
        self.assertTrue((root / ".harness/workflows/quick.md").exists())

        result = install(root, None, upgrade=True)
        for name in retired:
            self.assertFalse((root / name).exists(), name)
            self.assertIn(name, result["removed"])
        self.assertTrue((root / modified).is_file())
        self.assertNotIn(modified, result["removed"])
        self.assertFalse(old_dir.exists())
        new_manifest = read_json(root, ".harness/manifest.json")
        for name in retired:
            self.assertNotIn(name, new_manifest["files"])
        self.assertTrue((root / f".harness/workflows/{QUICK}.md").is_file())
        self.assertTrue((root / f".harness/workflows/{COMPLEX}.md").is_file())
        self.assertIn(".harness/roles/index.json", result["removed"])
        self.assertFalse((root / ".harness/roles/index.json").exists())
        self.assertFalse((root / ".harness/prompts/templates/task-brief.md").exists())
        self.assertTrue((root / ".harness/prompts/notes.md").is_file())
        self.assertTrue((root / f".opencode/commands/{QUICK}.md").is_file())
        self.assertNotIn(".harness/prompts/notes.md", result["removed"])
        self.assertFalse((root / ".harness/skills").exists())
        self.assertFalse((root / ".claude").exists())
        self.assertFalse(old_dir.parent.exists())
        self.assertFalse((root / ".opencode/agents").exists())
        self.assertFalse((root / ".harness/adapters/trae.md").exists())
        claude_text = (root / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("我的 Claude 规则", claude_text)
        self.assertNotIn("ai-harness:begin", claude_text)
        again = install(root, None, upgrade=True)
        self.assertEqual(again["removed"], [])

    def test_modified_retired_files_and_user_prompts_survive_upgrade(self):
        root = Path(tempfile.mkdtemp(dir=self.tmp.name))
        install(root, ["opencode"])
        manifest = read_json(root, ".harness/manifest.json")
        # A modified retired built-in skill and standard must be preserved, not deleted.
        old_skill = root / ".opencode/skills/harness-old/SKILL.md"
        old_skill.parent.mkdir(parents=True)
        old_skill.write_text("team customized old skill", encoding="utf-8")
        old_std = root / ".harness/standards/README.md"
        old_std.write_text("team customized standard note", encoding="utf-8")
        for path, previous in ((old_skill, "old builtin skill"), (old_std, "old standards readme")):
            rel = path.relative_to(root).as_posix()
            manifest["files"][rel] = {"kind": "file", "sha256": digest(previous.encode()),
                                      "tier": "default"}
        # A modified owned block in a retired adapter is preserved too.
        claude = root / "CLAUDE.md"
        claude_text = (
            "# 团队规则\n\n保留\n\n<!-- ai-harness:begin -->\n"
            "## starlink-harness 0.1.0\n\n团队改过的旧块\n<!-- ai-harness:end -->\n"
        )
        claude.write_text(claude_text, encoding="utf-8")
        manifest["files"]["CLAUDE.md"] = {
            "kind": "block", "sha256": digest("different old block".encode()), "tier": "default",
        }
        atomic(root, ".harness/manifest.json", encoded(manifest))
        # Known untouched shared prompt is retired; custom shared prompt is preserved.
        shared = root / ".harness/prompts/shared"
        shared.mkdir(parents=True)
        evidence = shared / "evidence.md"
        evidence.write_text(
            "# 证据规则（所有角色共享）\n\n1. 没有真实命令/文件/界面证据，就不能说“已通过”“已完成”。\n"
            "2. `.harness/profile.json` 的 `verified` 来自配置或实测；`inferred`/`unknown` 只能作假设。\n"
            "3. 修改后重新验证；检查之后源码又变，旧证据无效。\n"
            "4. 提交前记录：改了什么、运行了什么、输出是什么、仍有什么风险。\n"
            "5. 不篡改 gate、测试、验收标准或配置来让检查通过。\n",
            encoding="utf-8",
        )
        team_prompt = shared / "team-notes.md"
        team_prompt.write_text("团队 prompt", encoding="utf-8")
        analysis = root / ".harness/analysis"
        analysis.mkdir(parents=True)
        human_notes = analysis / "notes.md"
        human_notes.write_text("团队人工备注", encoding="utf-8")
        old_topic = analysis / "overview.md"
        old_topic.write_text("old generated topic", encoding="utf-8")
        custom_analysis = analysis / "team-extra.md"
        custom_analysis.write_text("团队补充", encoding="utf-8")

        result = install(root, None, upgrade=True)
        self.assertTrue(old_skill.is_file())
        self.assertTrue(old_std.is_file())
        self.assertEqual(claude.read_text(encoding="utf-8"), claude_text)
        self.assertTrue(team_prompt.is_file())
        self.assertFalse(evidence.exists())
        self.assertTrue(human_notes.is_file())
        self.assertFalse(old_topic.exists())
        self.assertTrue(custom_analysis.is_file())
        for name in (".opencode/skills/harness-old/SKILL.md",
                     ".harness/standards/README.md", "CLAUDE.md"):
            self.assertNotIn(name, result["removed"])
            self.assertNotIn(name, read_json(root, ".harness/manifest.json")["files"])
        self.assertIn(".harness/prompts/shared/evidence.md", result["removed"])

    def test_legacy_task_with_subtask_records_still_loads_and_finishes(self):
        new_task(self.root, COMPLEX, "历史子任务状态", "legacy-sub", acceptance=["ok"])
        path = self.root / task_path("legacy-sub", "task.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["subtasks"] = {"01-backend-实现-abcd": {"id": "01-backend-实现-abcd",
                                                   "role": "backend", "status": "ready"}}
        atomic(self.root, task_path("legacy-sub", "task.json"), encoded(data))
        context = task_context(self.root, "legacy-sub", "lead")
        self.assertNotIn("subtasks", context)
        self.assertNotIn("review_required", context)
        (self.root / task_path("legacy-sub", "plan.md")).write_text(
            "# 计划\n\n- 忽略历史子任务字段，按复杂流程交付\n", encoding="utf-8")
        approve_plan(self.root, "legacy-sub", "测试用户")
        self.assertTrue(check(self.root, "legacy-sub")["passed"])
        for key in ("requirements", "architecture", "risks", "verification"):
            record_evidence(self.root, "legacy-sub", key, f"{key} ok", "plan.md")
        self.assertEqual(finish(self.root, "legacy-sub", "历史任务可交付")["status"], "done")


if __name__ == "__main__":
    unittest.main()
