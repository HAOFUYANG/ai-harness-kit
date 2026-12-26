"""Machine-readable registries and default project-scaffold data."""
from __future__ import annotations

from .definitions import default_roles, default_workflows, load_catalog
from .storage import encoded


def _json(value):
    return encoded(value)


CUSTOM_README = """# custom/ — 用户自定义定义

这里的内容归你所有，升级 Harness 不会覆盖或删除。

- `roles/<id>.json`、`workflows/<id>.json`：新增角色 / 工作流；覆盖内置定义时写 `"overrides": "<id>"`，否则同名文件按冲突处理
- `standards/<pack-id>/*.md` + `standards_catalog.json`：项目规范包与路由（只放 Markdown，路由 JSON 放在 `custom/` 根目录）
- 工作流 `steps[].uses` 可声明 `skill` / `mcp` / `doc` 引用，Harness 只校验声明、不自动执行

完整示例与字段说明见仓库 `docs/standards.md` 与 `docs/context.md`。
"""


def _catalog_defaults():
    roles = default_roles()
    workflows = default_workflows()
    for role_id, role in roles.items():
        role["workflows"] = sorted(wid for wid, wf in workflows.items() if role_id in wf["roles"])
    return {"roles": roles, "workflows": workflows, "issues": []}


def workflows_registry(catalog=None) -> dict:
    """Compact metadata for read-only consumers such as the OpenCode TUI."""
    catalog = catalog or _catalog_defaults()
    workflows = {}
    for key, wf in catalog["workflows"].items():
        policy = wf.get("context_policy") or {}
        workflows[key] = {
            "title": wf.get("title", ""),
            "roles": list(wf.get("roles") or []),
            "skill_files": list(wf.get("skill_files") or []),
            "required_evidence": list(policy.get("required_evidence") or []),
        }
    return {"schema_version": 1, "workflows": workflows}


def definition_issues(catalog=None) -> list[dict]:
    return list((catalog or {}).get("issues") or [])


def skeleton_files(tools) -> dict[str, bytes]:
    """Additive project files installed with v0.4 (not registries / not generated analysis)."""
    files: dict[str, bytes] = {}
    files[".harness/.gitignore"] = (
        "# Local-only harness state (snapshots may contain raw file contents).\n"
        "backups/\n"
        ".lock/\n"
        "__pycache__/\n"
        "*.pyc\n"
    ).encode()
    files[".harness/update.json"] = _json({
        "schema_version": 1, "source": None, "last_update": None,
    })
    files[".harness/custom/README.md"] = CUSTOM_README.encode()
    return files


def registry_files(root, tools=None) -> dict[str, bytes]:
    """Generated index over the *effective* builtin + custom definitions.

    Registries are derived files: regenerate them from the current catalog on
    every install/upgrade; never treat a manual edit to an index as authorship.
    """
    catalog = load_catalog(root)
    return {".harness/workflows/index.json": _json(workflows_registry(catalog))}
