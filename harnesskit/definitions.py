"""Layered role/workflow definitions and declarative capability references.

Two ownership layers feed one generated catalog:

* **builtin** role and workflow definitions come from :mod:`harnesskit.templates`;
  their installed documentation files (``.harness/roles/*.md`` and
  ``.harness/workflows/*.md``) are *default* files in the install manifest.
* **custom** definitions live in ``.harness/custom/roles/*.json`` and
  ``.harness/custom/workflows/*.json``.  They are user-owned and never
  overwritten by an upgrade.

Custom definitions may add a new id or explicitly override a builtin id with
``"overrides": "<id>"``.  A same-id file without that marker is a collision and
is reported instead of silently shadowing a builtin.

Workflow steps are objects with a stable id, a human-readable title and an
optional ``uses`` list.  A reference is intentionally not executable: it is a
declarative pointer such as ``{"type": "skill", "target": "security-review"}``
or ``{"type": "mcp", "target": "sentry", "tool": "search_issues"}``.  The
validator is shape-based and type-agnostic, so future capability kinds can be
introduced without changing the definition schema or the update algorithm.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from .storage import HarnessError
from .templates import ROLES, WORKFLOWS

CUSTOM_ROOT = ".harness/custom"
CUSTOM_ROLES = f"{CUSTOM_ROOT}/roles"
CUSTOM_WORKFLOWS = f"{CUSTOM_ROOT}/workflows"

_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
_REF_TYPE_RE = re.compile(r"[a-z][a-z0-9_-]{0,39}")
_EVIDENCE_KEY_RE = re.compile(r"[a-z][a-z0-9_-]{0,39}")
_DEFAULT_ARTIFACTS = ["brief.md", "plan.md", "context.md", "delivery.md"]
CONTRACT_READ_MODES = ("required", "reference")
_DEFAULT_CONTEXT_POLICY = {
    "strategy": "targeted",
    "search_scope": "targeted",
    "contract_read": "required",
    "required_reads": [],
    "reference_reads": [],
    "deferred_reads": [],
    "required_evidence": [],
    "escalate_if": [],
    "standard_packs": [],
    "check_stages": [],
}
# Coding workflows were consolidated into starlink-task-quick / starlink-task-complex.
# Existing task directories keep their old workflow id; reading context, progress and
# finish resolve these aliases so completed or in-flight tasks stay usable.
LEGACY_WORKFLOW_ALIASES = {
    "quick": "starlink-task-quick",
    "bugfix": "starlink-task-quick",
    "starlink-task": "starlink-task-quick",
    "complex": "starlink-task-complex",
}


def resolve_workflow(catalog: dict, workflow_id: str) -> tuple[str, dict | None, str | None]:
    """Return (resolved_id, workflow, legacy_from) for a task's workflow id."""
    workflows = catalog.get("workflows") or {}
    if workflow_id in workflows:
        return workflow_id, workflows[workflow_id], None
    alias = LEGACY_WORKFLOW_ALIASES.get(workflow_id)
    if alias and alias in workflows:
        return alias, workflows[alias], workflow_id
    return workflow_id, None, None


def _issue(code: str, kind: str, ident: str, message: str, path: str | None = None) -> dict:
    value = {"code": code, "kind": kind, "id": ident, "message": message}
    if path:
        value["path"] = path
    return value


def _is_id(value: Any) -> bool:
    return isinstance(value, str) and bool(_ID_RE.fullmatch(value))


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise HarnessError(f"{label} 必须是非空字符串")
    return value.strip()


def _string_list(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise HarnessError(f"{label} 必须是非空字符串数组")
    return [item.strip() for item in value]


def _normalize_context_policy(value: Any) -> dict:
    """Normalize workflow-scoped context routing and completion evidence.

    Older custom workflows may omit these fields.  They inherit a conservative
    targeted policy instead of being rejected or silently reading everything.
    """
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise HarnessError("workflow.context_policy 必须是对象")
    result = dict(_DEFAULT_CONTEXT_POLICY)
    for key in ("strategy", "search_scope"):
        result[key] = _text(value.get(key, result[key]), f"workflow.context_policy.{key}")
    contract_read = value.get("contract_read", result["contract_read"])
    if contract_read not in CONTRACT_READ_MODES:
        raise HarnessError("workflow.context_policy.contract_read 只能是 required 或 reference")
    result["contract_read"] = contract_read
    for key in ("required_reads", "reference_reads", "deferred_reads",
                "required_evidence", "escalate_if", "standard_packs"):
        result[key] = _string_list(value.get(key, result[key]),
                                   f"workflow.context_policy.{key}")
    for key in result["required_evidence"]:
        if not _EVIDENCE_KEY_RE.fullmatch(key):
            raise HarnessError("workflow.context_policy.required_evidence 的 key 必须是小写字母开头的 slug")
    result["required_evidence"] = list(dict.fromkeys(result["required_evidence"]))
    result["standard_packs"] = list(dict.fromkeys(result["standard_packs"]))
    raw_stages = value.get("check_stages")
    if raw_stages is None:
        result["check_stages"] = []
    else:
        from .analysis import CHECKABLE_STAGES
        stages = _string_list(raw_stages, "workflow.context_policy.check_stages")
        if not stages:
            raise HarnessError("workflow.context_policy.check_stages 若声明则不能为空数组")
        if "build" in stages:
            raise HarnessError("workflow.context_policy.check_stages 不能包含 build（内置工作流不运行 build）")
        unknown = sorted(set(stages) - set(CHECKABLE_STAGES))
        if unknown:
            raise HarnessError(
                "workflow.context_policy.check_stages 含未知阶段：" + ", ".join(unknown)
                + "（可选：" + ", ".join(CHECKABLE_STAGES) + "）"
            )
        result["check_stages"] = list(dict.fromkeys(stages))
    return result


def normalize_references(value: Any) -> list[dict]:
    """Validate and normalise workflow/role ``uses`` entries.

    Accepted shapes::

        "skill:security-review"
        {"type": "skill", "target": "security-review"}
        {"type": "mcp", "target": "sentry", "tool": "search_issues"}

    ``type`` is an open namespace, not a closed enum.  This is the extension
    point for future capability kinds; execution (if any) belongs to the host
    tool and is deliberately outside the Harness runtime.
    """
    if value is None:
        return []
    if not isinstance(value, list):
        raise HarnessError("uses 必须是数组")
    result = []
    for index, raw in enumerate(value):
        if isinstance(raw, str):
            if ":" not in raw:
                raise HarnessError(f"uses[{index}] 字符串必须写成 type:target")
            ref_type, target = raw.split(":", 1)
            item = {"type": ref_type.strip(), "target": target.strip()}
        elif isinstance(raw, dict):
            ref_type = raw.get("type")
            target = raw.get("target", raw.get("id"))
            item = dict(raw)
            if "id" in item and "target" not in item:
                item["target"] = item.pop("id")
            item["type"] = ref_type
            item["target"] = target
        else:
            raise HarnessError(f"uses[{index}] 必须是 type:target 字符串或对象")
        if not isinstance(item.get("type"), str) or not _REF_TYPE_RE.fullmatch(item["type"]):
            raise HarnessError(f"uses[{index}].type 必须是小写字母开头的引用类型")
        if not isinstance(item.get("target"), str) or not item["target"].strip():
            raise HarnessError(f"uses[{index}].target 必须是非空字符串")
        item["target"] = item["target"].strip()
        if "required" in item and not isinstance(item["required"], bool):
            raise HarnessError(f"uses[{index}].required 必须是布尔值")
        result.append(item)
    return result


def reference_label(ref: dict) -> str:
    """Small textual label used in generated prompts (not an execution API)."""
    target = ref.get("target", "")
    extra = ref.get("tool")
    return f"{ref.get('type', 'reference')}:{target}" + (f".{extra}" if extra else "")


def _normalize_step(raw: Any, number: int) -> dict:
    if isinstance(raw, str):
        title = _text(raw, f"steps[{number - 1}]")
        return {"id": f"step-{number}", "title": title, "uses": []}
    if not isinstance(raw, dict):
        raise HarnessError(f"steps[{number - 1}] 必须是字符串或对象")
    title = raw.get("title", raw.get("name", raw.get("text")))
    step = {
        "id": _text(raw.get("id", f"step-{number}"), f"steps[{number - 1}].id"),
        "title": _text(title, f"steps[{number - 1}].title"),
        "uses": normalize_references(raw.get("uses", [])),
    }
    if raw.get("description") is not None:
        step["description"] = _text(raw["description"], f"steps[{number - 1}].description")
    if raw.get("roles") is not None:
        step["roles"] = _string_list(raw["roles"], f"steps[{number - 1}].roles")
    return step


def _normalize_steps(value: Any) -> list[dict]:
    if not isinstance(value, list) or not value:
        raise HarnessError("steps 必须是非空数组")
    steps = [_normalize_step(item, index) for index, item in enumerate(value, 1)]
    ids = [step["id"] for step in steps]
    if len(ids) != len(set(ids)):
        raise HarnessError("steps 的 id 不能重复")
    if any(not _ID_RE.fullmatch(step["id"]) for step in steps):
        raise HarnessError("step.id 只能包含字母、数字、下划线和连字符")
    return steps


def workflow_record(identifier: str, payload: dict, *, origin: str) -> dict:
    """Normalise a default/custom workflow into the public catalog shape."""
    if not _is_id(identifier):
        raise HarnessError("workflow id 不合法")
    if not isinstance(payload, dict):
        raise HarnessError("workflow 必须是对象")
    command = str(payload.get("command") or f"harness-{identifier}")
    if not _is_id(command):
        raise HarnessError("workflow.command 不合法")
    plan_approval = payload.get("plan_approval", False)
    if not isinstance(plan_approval, bool):
        raise HarnessError("workflow.plan_approval 必须是布尔值")
    default_mode = ("quick" if identifier.endswith("-quick") else
                    "complex" if identifier.endswith("-complex") else
                    "research" if identifier == "research" else identifier)
    mode = payload.get("mode", default_mode)
    if not isinstance(mode, str) or not mode.strip():
        raise HarnessError("workflow.mode 必须是非空字符串")
    record = {
        "title": _text(payload.get("title"), "workflow.title"),
        "command": command,
        "mode": mode.strip(),
        "prompt": f".harness/workflows/{identifier}.md" if origin == "builtin"
        else f"{CUSTOM_WORKFLOWS}/{identifier}.json",
        "roles": _string_list(payload.get("roles", []), "workflow.roles"),
        "steps": _normalize_steps(payload.get("steps")),
        "deliverables": _string_list(payload.get("deliverables", []), "workflow.deliverables"),
        "skill_files": _string_list(payload.get("skill_files", []), "workflow.skill_files"),
        "required_artifacts": _string_list(payload.get("required_artifacts", _DEFAULT_ARTIFACTS),
                                            "workflow.required_artifacts"),
        "required_gates": _string_list(payload.get("required_gates", []), "workflow.required_gates"),
        "plan_approval": plan_approval,
        "context_policy": _normalize_context_policy(payload.get("context_policy")),
        "version": int(payload.get("version", 1)),
        "origin": origin,
    }
    if record["version"] < 1:
        raise HarnessError("workflow.version 必须是正整数")
    return record


def default_roles() -> dict[str, dict]:
    roles = {}
    for identifier, (title, description) in ROLES.items():
        roles[identifier] = {
            "title": title,
            "description": description,
            "prompt": f".harness/roles/{identifier}.md",
            "origin": "builtin",
            "uses": [],
        }
    return roles


def default_workflows() -> dict[str, dict]:
    result = {}
    for identifier, payload in WORKFLOWS.items():
        result[identifier] = workflow_record(identifier, payload, origin="builtin")
    return result


def _read_custom_file(path: Path) -> tuple[Any, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, ValueError, UnicodeError) as exc:
        return None, f"无法读取自定义定义：{exc}"


def _load_custom_role(path: Path, identifier: str, payload: Any, issues: list[dict]) -> dict | None:
    try:
        if not isinstance(payload, dict):
            raise HarnessError("自定义 role 必须是 JSON 对象")
        record = {
            "title": _text(payload.get("title"), "role.title"),
            "description": _text(payload.get("description"), "role.description"),
            "prompt": f"{CUSTOM_ROLES}/{path.name}",
            "instructions": _text(payload.get("instructions"), "role.instructions"),
            "uses": normalize_references(payload.get("uses", [])),
            "origin": "custom",
        }
        override = payload.get("overrides")
        if override is not None and override != identifier:
            raise HarnessError("overrides 必须等于文件名中的 id")
        if override:
            record["overrides"] = override
        return record
    except HarnessError as exc:
        issues.append(_issue("invalid-definition", "role", identifier, str(exc), path.as_posix()))
        return None


def _load_custom_workflow(path: Path, identifier: str, payload: Any, issues: list[dict],
                          role_ids: set[str]) -> dict | None:
    try:
        record = workflow_record(identifier, payload, origin="custom")
        record["prompt"] = f"{CUSTOM_WORKFLOWS}/{path.name}"
        missing = sorted(set(record["roles"]) - role_ids)
        if missing:
            raise HarnessError("workflow 引用了未知角色：" + ", ".join(missing))
        override = payload.get("overrides")
        if override is not None and override != identifier:
            raise HarnessError("overrides 必须等于文件名中的 id")
        if override:
            record["overrides"] = override
        return record
    except (HarnessError, TypeError, ValueError) as exc:
        issues.append(_issue("invalid-definition", "workflow", identifier, str(exc), path.as_posix()))
        return None


def load_catalog(root: Path) -> dict:
    """Compose builtin + custom definitions and report collisions.

    The returned dict has ``roles``, ``workflows`` and ``issues``.  A custom
    file whose id already exists as a builtin is accepted only with an explicit
    ``"overrides": "<id>"``; otherwise it is reported as an error and the
    builtin stays in effect.
    """
    root = Path(root)
    roles = default_roles()
    workflows = default_workflows()
    issues: list[dict] = []

    roles_dir = root / CUSTOM_ROLES
    if roles_dir.is_dir():
        for path in sorted(roles_dir.glob("*.json")):
            identifier = path.stem
            if not _is_id(identifier):
                issues.append(_issue("invalid-id", "role", identifier, "文件名不是合法 id", path.as_posix()))
                continue
            payload, error = _read_custom_file(path)
            if error:
                issues.append(_issue("invalid-json", "role", identifier, error, path.as_posix()))
                continue
            record = _load_custom_role(path, identifier, payload, issues)
            if record is None:
                continue
            if identifier in roles:
                if not isinstance(payload, dict) or payload.get("overrides") != identifier:
                    issues.append(_issue(
                        "id-collision", "role", identifier,
                        "自定义 role 与内置 role 同名；如要覆盖，请写 \"overrides\": \"" + identifier + "\"",
                        path.as_posix(),
                    ))
                    continue
                record["origin"] = "custom"
                record["overrides"] = identifier
            roles[identifier] = record

    workflow_dir = root / CUSTOM_WORKFLOWS
    if workflow_dir.is_dir():
        for path in sorted(workflow_dir.glob("*.json")):
            identifier = path.stem
            if not _is_id(identifier):
                issues.append(_issue("invalid-id", "workflow", identifier, "文件名不是合法 id", path.as_posix()))
                continue
            payload, error = _read_custom_file(path)
            if error:
                issues.append(_issue("invalid-json", "workflow", identifier, error, path.as_posix()))
                continue
            record = _load_custom_workflow(path, identifier, payload, issues, set(roles))
            if record is None:
                continue
            if identifier in workflows:
                if not isinstance(payload, dict) or payload.get("overrides") != identifier:
                    issues.append(_issue(
                        "id-collision", "workflow", identifier,
                        "自定义 workflow 与内置 workflow 同名；如要覆盖，请写 \"overrides\": \"" + identifier + "\"",
                        path.as_posix(),
                    ))
                    continue
                record["origin"] = "custom"
                record["overrides"] = identifier
            workflows[identifier] = record

    try:
        from .standards import standard_pack_ids
        known_packs = set(standard_pack_ids(root))
    except HarnessError as exc:
        issues.append(_issue("invalid-standard-catalog", "workflow", "*", str(exc)))
        known_packs = set()
    for workflow_id, record in workflows.items():
        for pack_id in record["context_policy"].get("standard_packs", []):
            if pack_id not in known_packs:
                issues.append(_issue(
                    "unknown-standard-pack", "workflow", workflow_id,
                    f"workflow.context_policy.standard_packs 引用了未知标准包：{pack_id}",
                ))

    # Derived navigation fields are rebuilt from the final composed catalog.
    for role_id, role in roles.items():
        role["workflows"] = sorted(wid for wid, wf in workflows.items() if role_id in wf["roles"])

    # A default reference file absent from disk is not a metadata problem: the
    # markdown is installed separately.  This module only owns definitions.
    return {"roles": roles, "workflows": workflows, "issues": issues}


def blocking_issues(catalog: dict) -> list[dict]:
    """Definition problems that must be fixed before install/upgrade writes."""
    return [item for item in catalog.get("issues", [])
            if item.get("code") in {"invalid-definition", "invalid-json", "invalid-id", "id-collision"}]


def workflow_text_for(root: Path, identifier: str) -> tuple[dict, str]:
    """Return (definition, prompt text) for a builtin or custom workflow."""
    from .templates import workflow_text

    catalog = load_catalog(root)
    workflow = catalog["workflows"].get(identifier)
    if workflow is None:
        raise HarnessError(f"未知工作流程：{identifier}")
    return workflow, workflow_text(identifier, workflow)


def role_text_for(root: Path, identifier: str) -> tuple[dict, str]:
    """Return (definition, prompt text) for a builtin or custom role."""
    from .templates import COMMON_ROLE_GUIDANCE, role_text

    catalog = load_catalog(root)
    role = catalog["roles"].get(identifier)
    if role is None:
        raise HarnessError(f"未知角色：{identifier}")
    if role.get("origin") == "builtin":
        return role, role_text(identifier)
    text = (f"# {role['title']} ({identifier})\n\n{role['description']}\n\n"
            f"{role.get('instructions', '')}\n\n"
            "输入：任务 brief.md、相关代码、上下文和依赖结果。\n"
            + COMMON_ROLE_GUIDANCE)
    return role, text
