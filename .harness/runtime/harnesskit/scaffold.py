"""Machine-readable registries and default project-scaffold data."""
from __future__ import annotations

from .content import (
    EXTENSIONS_README, HARNESS_README, LOGS_README, MEMORY_README,
    PROMPTS_README, PROMPT_TEMPLATES, ROLE_TOPICS, SHARED_RULES, WIKI_README,
)
from .definitions import default_roles, default_workflows, load_catalog
from .storage import encoded


def _json(value):
    return encoded(value)


CUSTOM_README = """# custom/ — 用户自定义定义

这里的内容归你所有，升级 Harness 不会覆盖或删除。

- `roles/<id>.json`：新增角色
- `workflows/<id>.json`：新增工作流程，`steps[].uses` 可声明 `skill` / `mcp` / `doc` 等引用
- `prompts/`：你自己的提示词、检查清单、文档，可在 step 里用 `{"type": "doc", "target": "..."}` 引用

要改写内置角色/流程，用同名文件并显式写 `"overrides": "<id>"`。
不写 `overrides` 的同名文件会作为冲突报出，不会悄悄覆盖内置定义。

最小角色示例（`custom/roles/security-reviewer.json`）：

```json
{
  "title": "安全审查",
  "description": "从权限、机密性和攻击面审查变更。",
  "context_topics": ["overview", "conventions", "quality", "risks"],
  "instructions": "先读 brief 与相关 diff，再逐条列出安全发现。"
}
```

最小工作流示例（`custom/workflows/security-review.json`）：

```json
{
  "title": "安全审查",
  "roles": ["lead", "security-reviewer", "reviewer"],
  "steps": [
    {"title": "确认改动范围与威胁模型", "roles": ["lead"]},
    {"title": "执行安全检查", "roles": ["security-reviewer"],
     "uses": [{"type": "skill", "target": "security-review"}]},
    {"title": "独立复核并交付", "roles": ["reviewer"],
     "uses": ["mcp:security-scanner"]}
  ],
  "deliverables": ["安全审查结论", "修复建议与残余风险"]
}
```

`uses` 只是**声明引用**，Harness 本身不会自动调用 skill/MCP；由宿主工具或代理按实际能力执行。
`type` 是开放的命名空间（例如以后的 `prompt`、`tool` 或自定义能力），升级器只校验形状，不需要为每种引用改代码。
"""


def _public_role(role):
    value = {
        "title": role["title"], "description": role["description"],
        "prompt": role["prompt"], "mode": role.get("mode", "subagent"),
        "workflows": list(role.get("workflows") or []),
        "context_topics": list(role.get("context_topics") or []),
        "origin": role.get("origin", "builtin"), "uses": list(role.get("uses") or []),
    }
    if role.get("overrides"):
        value["overrides"] = role["overrides"]
    return value


def _public_workflow(workflow):
    value = dict(workflow)
    value.pop("origin", None)
    value["origin"] = workflow.get("origin", "builtin")
    return value


def _catalog_defaults():
    roles = default_roles()
    workflows = default_workflows()
    for role_id, role in roles.items():
        role["workflows"] = sorted(wid for wid, wf in workflows.items() if role_id in wf["roles"])
    return {"roles": roles, "workflows": workflows, "issues": []}


def roles_registry(catalog=None) -> dict:
    catalog = catalog or _catalog_defaults()
    return {"schema_version": 1,
            "roles": {key: _public_role(role) for key, role in catalog["roles"].items()}}


def workflows_registry(catalog=None) -> dict:
    catalog = catalog or _catalog_defaults()
    return {"schema_version": 1,
            "workflows": {key: _public_workflow(wf) for key, wf in catalog["workflows"].items()}}


def definition_issues(catalog=None) -> list[dict]:
    return list((catalog or {}).get("issues") or [])


def skeleton_files(tools) -> dict[str, bytes]:
    """Additive project files installed with v0.4 (not registries / not generated analysis)."""
    files: dict[str, bytes] = {}
    files[".harness/.gitignore"] = (
        "# Local-only harness state (snapshots may contain raw file contents).\n"
        "backups/\n"
        ".lock/\n"
    ).encode()
    files[".harness/update.json"] = _json({
        "schema_version": 1, "source": None, "last_update": None,
    })
    files[".harness/update/README.md"] = (
        "# Harness update\n\n"
        "- 入口：`/harness-update <source>` 或 `python3 .harness/run.py update --source <checkout>`。\n"
        "- 更新源、上次成功更新记录：`.harness/update.json`（本项目持久数据，升级不覆盖）。\n"
        "- 更新前可 `--dry-run`；它调用新源自己的 `harness.py upgrade`。\n"
        "- 不要手改 `.harness/tasks`、`.harness/memory` 或受管文件；升级会校验 protected_unchanged。\n"
    ).encode()
    files[".harness/README.md"] = HARNESS_README.encode()
    files[".harness/prompts/README.md"] = PROMPTS_README.encode()
    files[".harness/custom/README.md"] = CUSTOM_README.encode()
    for name, text in SHARED_RULES.items():
        files[f".harness/prompts/shared/{name}"] = text.encode()
    for name, text in PROMPT_TEMPLATES.items():
        files[f".harness/prompts/templates/{name}"] = text.encode()
    files[".harness/logs/README.md"] = LOGS_README.encode()
    files[".harness/memory/README.md"] = MEMORY_README.encode()
    files[".harness/extensions/README.md"] = EXTENSIONS_README.encode()
    files[".harness/extensions/index.json"] = _json({"schema_version": 1, "extensions": {}})
    files[".harness/wiki/README.md"] = WIKI_README.encode()
    files[".harness/memory/index.json"] = _json({"schema_version": 1, "entries": []})
    files[".harness/memory/inbox/README.md"] = (
        "# memory/inbox\n\n候选记忆先放这里；经负责人/主 Agent 复核后才进入 active。\n"
    ).encode()
    files[".harness/memory/decisions/README.md"] = (
        "# decisions\n\nADR-0001-<slug>.md。每条引用任务/代码/日期。\n"
    ).encode()
    files[".harness/memory/lessons/README.md"] = (
        "# lessons\n\nL-0001-<slug>.md。每条写 Context / 结论 / 为什么 / 怎么用 / Evidence。\n"
    ).encode()
    return files


def registry_files(root, tools=None) -> dict[str, bytes]:
    """Generated index over the *effective* builtin + custom definitions.

    Registries are derived files: regenerate them from the current catalog on
    every install/upgrade; never treat a manual edit to an index as authorship.
    """
    catalog = load_catalog(root)
    return {
        ".harness/roles/index.json": _json(roles_registry(catalog)),
        ".harness/workflows/index.json": _json(workflows_registry(catalog)),
    }
