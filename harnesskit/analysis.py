"""Read-only, evidence-first project scanning for the harness scaffold.

The analyzer intentionally has no third-party dependencies and never runs
project commands.  It is an accelerator for project-specific context, not a
replacement for a real verifier.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any


from . import __version__
from .storage import apply, encoded, read_bytes

PROFILE = ".harness/profile.json"
OLD_PROJECT_PLACEHOLDER = (
    "# 项目上下文（项目维护，升级保留）\n\n"
    "请填写：技术栈、目录边界、启动命令、测试命令、接口约束、交付要求。\n"
    "存量接入先做只读调查；不要根据模板臆测项目技术栈。\n"
)

_IGNORED_DIRS = {
    ".git", ".harness", ".opencode", ".claude", ".agents", ".codex",
    "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "dist", "build", ".next", "coverage", ".tox",
    ".idea", "target",
}
_IGNORED_ROOT_FILES = {"AGENTS.md", "CLAUDE.md", "opencode.jsonc", ".DS_Store"}
_IGNORED_NAMES = {".DS_Store"}

_TECH = {
    "vue": "Vue", "react": "React", "next": "Next.js", "nuxt": "Nuxt",
    "vite": "Vite", "typescript": "TypeScript", "element-plus": "Element Plus",
    "pinia": "Pinia", "vue-router": "Vue Router", "axios": "Axios",
    "unocss": "UnoCSS", "tailwindcss": "Tailwind CSS", "vitest": "Vitest",
    "playwright": "Playwright", "eslint": "ESLint", "prettier": "Prettier",
    "stylelint": "Stylelint", "jest": "Jest", "@vue/test-utils": "Vue Test Utils",
}
_EXT_LANG = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".vue": "Vue", ".js": "JavaScript",
    ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".py": "Python", ".java": "Java", ".go": "Go", ".rs": "Rust",
    ".css": "CSS", ".scss": "CSS", ".less": "CSS", ".html": "HTML",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
}
_GATE_CANDIDATES = {
    "typecheck": ("type-check", "typecheck", "check:types", "types"),
    "lint": ("lint:check", "lint"),
    "format": ("format:check", "format"),
    "style": ("style:check", "style"),
    "test": ("test", "test:unit", "test:run"),
    "build": ("build",),
}


def _read_text(root: Path, relative: str, limit: int = 120_000) -> str:
    try:
        data = read_bytes(root, relative)
    except (OSError, Exception):
        data = None
    if data is None:
        path = root / relative
        if not path.is_file() or path.is_symlink():
            return ""
        try:
            data = path.read_bytes()
        except OSError:
            return ""
    return data[:limit].decode("utf-8", errors="replace")


def _load_json(root: Path, relative: str) -> dict[str, Any]:
    try:
        value = json.loads(_read_text(root, relative, 4_000_000) or "null")
    except (ValueError, TypeError):
        return {}
    return value if isinstance(value, dict) else {}


def _load_workspace_packages(root: Path) -> bool:
    if (root / "pnpm-workspace.yaml").is_file():
        return True
    pkg = _load_json(root, "package.json")
    return bool(pkg.get("workspaces"))


def _package_manager(root: Path, pkg: dict[str, Any]) -> str:
    declared = pkg.get("packageManager")
    if isinstance(declared, str) and declared.strip():
        return declared.strip()
    for name, lock in (("pnpm", "pnpm-lock.yaml"), ("yarn", "yarn.lock"),
                       ("npm", "package-lock.json")):
        if (root / lock).exists():
            return name
    return "npm"


def _package_manager_name(spec: str) -> str:
    return spec.split("@", 1)[0] if "@" in spec else spec


def _scripts(pkg: dict[str, Any]) -> dict[str, str]:
    value = pkg.get("scripts")
    if not isinstance(value, dict):
        return {}
    return {str(k): str(v) for k, v in value.items() if isinstance(k, str) and isinstance(v, str)}


def _is_mutating_script(command: str) -> bool:
    return bool(re.search(r"(?<!\S)--(?:fix|write)(?!\S)", command))


def _node_gates(scripts: dict[str, str], pm: str) -> tuple[list[dict[str, Any]], list[str]]:
    gates: list[dict[str, Any]] = []
    excluded: list[str] = []
    for name, candidates in _GATE_CANDIDATES.items():
        chosen = None
        for script in candidates:
            command = scripts.get(script)
            if command is None:
                continue
            if _is_mutating_script(command):
                excluded.append(script)
                continue
            chosen = script
            break
        if chosen is None:
            continue
        gates.append({
            "name": name,
            "argv": [pm, "run", chosen],
            "timeout_seconds": 300 if name in {"build", "test"} else 180,
            "source": f"package.json#scripts.{chosen}",
            "status": "candidate",
        })
    # Also make sure a known destructive script is not silently recommended.
    for script, command in scripts.items():
        if _is_mutating_script(command) and script not in excluded:
            excluded.append(script)
    return gates, sorted(set(excluded))


def _node_commands(scripts: dict[str, str], pm: str) -> dict[str, Any]:
    commands: dict[str, Any] = {"install": [pm, "install"]}
    for name in ("dev", "build", "type-check", "typecheck", "lint:check", "format:check",
                 "style:check", "test", "check"):
        if name in scripts:
            key = name.replace("-", "_").replace(":", "_")
            commands[key] = [pm, "run", name]
    commands["scripts"] = {k: v for k, v in sorted(scripts.items())}
    return commands


def _detect_node(root: Path, pkg: dict[str, Any]) -> dict[str, Any] | None:
    if not pkg:
        return None
    deps: dict[str, str] = {}
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        value = pkg.get(section)
        if isinstance(value, dict):
            for key, item in value.items():
                if isinstance(key, str) and isinstance(item, str):
                    deps[key] = item
    stacks: list[dict[str, Any]] = []
    for key in sorted(deps):
        if key in _TECH:
            stacks.append({"id": key, "name": _TECH[key], "declared": deps[key],
                           "source": "package.json#dependencies"})
    pm_spec = _package_manager(root, pkg)
    pm = _package_manager_name(pm_spec)
    scripts = _scripts(pkg)
    gates, excluded = _node_gates(scripts, pm)
    runtime = {"node": (pkg.get("engines") or {}).get("node") if isinstance(pkg.get("engines"), dict) else None,
               "package_manager": pm_spec}
    return {"stacks": stacks, "runtime": runtime, "commands": _node_commands(scripts, pm),
            "gates": gates, "excluded_scripts": excluded, "package_manager": pm,
            "scripts": scripts}


def _simple_other_stacks(root: Path) -> list[dict[str, Any]]:
    """Very small detectors so non-JS repositories still get a profile."""
    found: list[dict[str, Any]] = []
    if (root / "pom.xml").exists() or (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        found.append({"id": "java", "name": "Java", "declared": None,
                      "source": "pom.xml" if (root / "pom.xml").exists() else "build.gradle"})
    if (root / "pyproject.toml").exists() or (root / "requirements.txt").exists():
        found.append({"id": "python", "name": "Python", "declared": None,
                      "source": "pyproject.toml" if (root / "pyproject.toml").exists() else "requirements.txt"})
    if (root / "go.mod").exists():
        found.append({"id": "go", "name": "Go", "declared": None, "source": "go.mod"})
    if (root / "Cargo.toml").exists():
        found.append({"id": "rust", "name": "Rust", "declared": None, "source": "Cargo.toml"})
    return found


def _license_value(root: Path, pkg: dict[str, Any]) -> str | None:
    value = pkg.get("license")
    if isinstance(value, str) and value.strip():
        return value.strip()
    text = _read_text(root, "LICENSE", 3000)
    if "MIT" in text.upper():
        return "MIT"
    if "Apache" in text:
        return "Apache-2.0"
    return None


def _languages(root: Path) -> list[str]:
    if not root.is_dir():
        return []
    counts: dict[str, int] = {}
    for parent, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in _IGNORED_DIRS and not (Path(parent) / d).is_symlink())
        for name in files:
            if name in _IGNORED_NAMES:
                continue
            ext = Path(name).suffix.lower()
            if ext in _EXT_LANG:
                lang = _EXT_LANG[ext]
                counts[lang] = counts.get(lang, 0) + 1
    return [lang for lang, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:8]]


def _file_names(root: Path, candidates: tuple[str, ...]) -> list[str]:
    return [name for name in candidates if (root / name).is_file()]


def _input_digest(root: Path) -> str:
    """Hash a bounded snapshot of project inputs (not generated harness files)."""
    if not root.is_dir():
        return "sha256:missing-root"
    hasher = hashlib.sha256()
    total = 0
    seen = 0
    for parent, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in _IGNORED_DIRS and not (Path(parent) / d).is_symlink())
        for name in sorted(files):
            if name in _IGNORED_NAMES:
                continue
            rel = Path(parent, name).relative_to(root).as_posix()
            if rel in _IGNORED_ROOT_FILES:
                continue
            path = Path(parent) / name
            seen += 1
            if seen > 5000:
                continue
            try:
                stat = path.stat()
                hasher.update(rel.encode("utf-8") + b"\0" + str(stat.st_size).encode() + b"\0")
                if stat.st_size <= 2 * 1024 * 1024 and total < 64 * 1024 * 1024:
                    total += stat.st_size
                    if path.is_symlink():
                        hasher.update(os.readlink(path).encode())
                    else:
                        with path.open("rb") as fh:
                            while True:
                                chunk = fh.read(1024 * 1024)
                                if not chunk:
                                    break
                                hasher.update(chunk)
                elif path.is_symlink():
                    hasher.update(os.readlink(path).encode())
            except OSError:
                hasher.update(b"<unreadable>")
    if seen > 5000:
        hasher.update(b"<truncated>")
    return "sha256:" + hasher.hexdigest()


def current_input_digest(root: Path) -> str:
    """Public helper for doctor: does the stored profile still match inputs?"""
    return _input_digest(Path(root))


def _facts(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """A few stable, cite-able facts; detailed tables stay in profile itself."""
    facts: list[dict[str, Any]] = []
    project = profile.get("project", {})
    if project.get("name"):
        facts.append({"id": "F-001", "text": f"项目名称为 {project['name']}",
                      "source": "package.json#name", "confidence": "verified"})
    runtime = profile.get("runtime", {})
    if runtime.get("package_manager"):
        facts.append({"id": "F-002", "text": f"包管理器声明为 {runtime['package_manager']}",
                      "source": "package.json#packageManager", "confidence": "verified"})
    if runtime.get("node"):
        facts.append({"id": "F-003", "text": f"Node 约束为 {runtime['node']}",
                      "source": "package.json#engines.node", "confidence": "verified"})
    for index, stack in enumerate(profile.get("stacks", []), 4):
        facts.append({"id": f"F-{index:03d}", "text": f"{stack['name']} {stack.get('declared') or ''}".strip(),
                      "source": stack.get("source"), "confidence": "verified"})
    return facts[:20]


_TEST_GATE_HINTS = ("test", "unittest", "pytest", "vitest", "jest")


def has_test_gate(gates: Any) -> bool:
    """Whether a gate list clearly includes a test command (advisory check)."""
    if not isinstance(gates, list):
        return False
    for gate in gates:
        if not isinstance(gate, dict):
            continue
        argv = gate.get("argv") if isinstance(gate.get("argv"), list) else []
        text = " ".join([str(gate.get("name", ""))] + [str(part) for part in argv]).lower()
        if any(hint in text for hint in _TEST_GATE_HINTS):
            return True
    return False


def configured_gates(root: Path) -> list[dict[str, Any]]:
    """Read gates actually configured in .harness/config.json.

    Malformed entries are skipped: analyze stays read-only and tolerant, and
    `check` remains the place that validates config strictly.
    """
    cfg = _load_json(root, ".harness/config.json")
    gates = cfg.get("gates") if isinstance(cfg, dict) else None
    if not isinstance(gates, list):
        return []
    result: list[dict[str, Any]] = []
    for gate in gates:
        if not isinstance(gate, dict):
            continue
        name, argv = gate.get("name"), gate.get("argv")
        if not isinstance(name, str) or not name.strip():
            continue
        if not isinstance(argv, list) or not argv or any(not isinstance(part, str) or not part for part in argv):
            continue
        item: dict[str, Any] = {"name": name, "argv": list(argv)}
        timeout = gate.get("timeout_seconds")
        if isinstance(timeout, int) and not isinstance(timeout, bool):
            item["timeout_seconds"] = timeout
        result.append(item)
    return result


def normalize_gates(gates: Any) -> list[tuple[str, tuple[str, ...], int | None]]:
    """Comparable gate tuples so doctor/analyze can detect drift between copies."""
    result: list[tuple[str, tuple[str, ...], int | None]] = []
    if not isinstance(gates, list):
        return result
    for gate in gates:
        if not isinstance(gate, dict):
            continue
        name, argv = gate.get("name"), gate.get("argv")
        if not isinstance(name, str) or not isinstance(argv, list):
            continue
        timeout = gate.get("timeout_seconds")
        if not isinstance(timeout, int) or isinstance(timeout, bool):
            timeout = None
        result.append((name, tuple(str(part) for part in argv), timeout))
    return result


def build_analysis(root: Path) -> dict[str, Any]:
    """Return the profile and generated project.md without writing."""
    root = Path(root)
    pkg = _load_json(root, "package.json")
    node = _detect_node(root, pkg)
    stacks = list(node["stacks"]) if node else []
    stacks.extend(_simple_other_stacks(root))
    runtime: dict[str, Any] = {}
    commands: dict[str, Any] = {}
    candidate_gates: list[dict[str, Any]] = []
    excluded_scripts: list[str] = []
    if node:
        runtime.update(node["runtime"])
        commands.update(node["commands"])
        candidate_gates = node["gates"]
        excluded_scripts = node["excluded_scripts"]
    configured = configured_gates(root)
    # Config.json is seeded from manifest candidates on first install, so an
    # identical config copy must not churn profile.json (install stays
    # idempotent).  Any divergence means the team owns the configured gates.
    if configured and normalize_gates(configured) == normalize_gates(candidate_gates):
        configured = []
    # Configured gates are what `check` actually runs; manifest-derived
    # candidates are only a suggestion until `.harness/config.json` has gates.
    gates = configured or candidate_gates
    gates_source = "configured" if configured else ("candidate" if candidate_gates else "none")

    gaps: list[dict[str, Any]] = []
    if not gates:
        gaps.append({"id": "G-001", "kind": "no-gates", "severity": "warning",
                     "detail": "未发现可用的候选质量门禁；check/loop/finish 无法通过。"})
    if not (has_test_gate(configured) or has_test_gate(candidate_gates)):
        gaps.append({"id": "G-002", "kind": "missing-test", "severity": "warning",
                     "detail": "未发现 test 脚本或可确认的测试命令；不要宣称已有自动化测试。"})
    if not (root / ".git").exists():
        gaps.append({"id": "G-003", "kind": "no-git", "severity": "info",
                     "detail": "当前目录没有 .git；无法使用 git diff/commit 作为完整证据链。"})
    if gates:
        gaps.append({"id": "G-004", "kind": "gates-unverified", "severity": "info",
                     "detail": "gates 仅从配置解析，尚未在本机实际运行验证；以 check 的 runs 证据为准。"})

    risks: list[dict[str, Any]] = []
    for script in excluded_scripts:
        risks.append({"kind": "mutating-script", "severity": "warning",
                      "detail": f"脚本 `{script}` 含 --fix/--write，可能修改源码；未作为 gate。"})
    if not (root / ".git").exists():
        risks.append({"kind": "no-git", "severity": "info",
                      "detail": "没有 .git，无法用 commit/diff 追溯变更。"})
    for index, risk in enumerate(risks, 1):
        risk["id"] = f"R-{index:03d}"

    config_names = ("tsconfig.json", "eslint.config.ts", "eslint.config.js", "eslint.config.mjs",
                    ".prettierrc", ".prettierrc.json", ".prettierrc.yaml", ".prettierrc.yml",
                    ".editorconfig", "stylelint.config.cjs", "stylelint.config.js", "vite.config.ts",
                    "vite.config.js", "uno.config.ts", "tailwind.config.ts", ".husky")
    configs = _file_names(root, config_names) + (["husky"] if (root / ".husky").is_dir() else [])

    profile: dict[str, Any] = {
        "schema_version": 1,
        "generated": {"by": "ai-harness/analyze", "kit_version": __version__},
        "input_digest": _input_digest(root),
        "project": {
            "name": pkg.get("name") or root.name,
            "version": pkg.get("version"),
            "license": _license_value(root, pkg),
            "kind": ["monorepo"] if _load_workspace_packages(root) else (["application"] if pkg else ["unknown"]),
            "git": (root / ".git").exists(),
        },
        "runtime": runtime,
        "stacks": stacks,
        "languages": _languages(root),
        "commands": commands,
        "gates": gates,
        "gates_source": gates_source,
        "candidate_gates": candidate_gates,
        "gaps": gaps,
        "risks": risks,
        "detected_configs": configs,
        "facts": [],
    }
    profile["facts"] = _facts(profile)

    # Human-readable one-page entry.  It deliberately has no generated topic tree.
    project = profile["project"]
    tech = " · ".join(f"{s['name']} {s.get('declared') or ''}".strip() for s in stacks[:12]) or "（未识别）"
    runtime_line = ", ".join(f"{k}={v}" for k, v in runtime.items() if v) or "（未发现）"
    gates_show = "\n".join(
        f"- `{g['name']}`: `{' '.join(g['argv'])}`（config.json）" for g in configured
    ) or "\n".join(
        f"- `{g['name']}`: `{' '.join(g['argv'])}`（candidate）" for g in candidate_gates
    ) or "- 未配置 gate"
    gap_lines = "\n".join(f"- [{g['id']}] {g['detail']}" for g in gaps) or "- 暂无"
    project_md = f"""# 项目上下文（starlink-harness 自动摘要）

> 本文件是可人工维护的一页入口；机器事实在 `profile.json`。
> 自动快照 `input_digest`：`{profile['input_digest']}`。
> 命令是否通过仍须看 `check/runs` 的真实证据，不要只看本页。

## 项目

- **名称**：{project['name']} {project.get('version') or ''}
- **类型**：{', '.join(project.get('kind') or [])}
- **技术栈**：{tech}
- **运行时**：{runtime_line}
- **Git**：{'有' if project['git'] else '无'}

## 常用命令 / 质量门禁

{gates_show}

## 缺口（先别假装它们已解决）

{gap_lines}

## 阅读顺序

`.harness/CONTRACT.md` → 本文件 → `profile.json` → 当前任务文件。

## 人工补充区（自动分析不覆盖）

- 项目硬规则 / 团队约定：
- 目录所有权：
- 其它：
"""
    return {"profile": profile, "project_md": project_md}


PROJECT_MD_START = "# 项目上下文（starlink-harness 自动摘要）"
LEGACY_PROJECT_MD_START = "# 项目上下文（AI Harness 自动摘要）"
PROJECT_MANUAL_HEADING = "## 人工补充区（自动分析不覆盖）"


def merge_project_md(current_text: str | None, generated: str) -> str | None:
    """Keep the human appendix while refreshing the generated part of project.md.

    Returns None for a custom project.md whose structure we do not recognize,
    so an authored page is never overwritten by analyze/upgrade.
    """
    if current_text is None or current_text == OLD_PROJECT_PLACEHOLDER:
        return generated
    if not current_text.startswith((PROJECT_MD_START, LEGACY_PROJECT_MD_START)):
        return None
    if PROJECT_MANUAL_HEADING not in current_text or PROJECT_MANUAL_HEADING not in generated:
        return None
    manual = current_text.split(PROJECT_MANUAL_HEADING, 1)[1]
    generated_head = generated.split(PROJECT_MANUAL_HEADING, 1)[0]
    return generated_head + PROJECT_MANUAL_HEADING + manual


def analyze_files(root: Path, *, refresh: bool = True) -> dict[str, bytes]:
    """Return the two generated facts files: profile.json and project.md.

    ``profile.json`` is regenerable machine data.  ``project.md`` is refreshed
    only when missing, still the old 0.3.x template, or structurally an
    auto-generated page (its human appendix below PROJECT_MANUAL_HEADING is
    preserved).  No analysis topic documents are generated.
    """
    data = build_analysis(root)
    desired: dict[str, bytes] = {PROFILE: encoded(data["profile"])}
    current_project = read_bytes(root, ".harness/project.md")
    merged_project = merge_project_md(
        None if current_project is None else current_project.decode("utf-8", errors="replace"),
        data["project_md"],
    )
    if merged_project is not None:
        desired[".harness/project.md"] = merged_project.encode("utf-8")
    return desired


def run_analyze(root: Path, *, dry_run: bool = False, refresh: bool = True) -> dict[str, Any]:
    """Analyze and (unless dry_run) write results; CLI entry point."""
    root = Path(root)
    desired = analyze_files(root, refresh=refresh)
    changes: dict[str, bytes] = {}
    for name, payload in desired.items():
        current = read_bytes(root, name)
        if current != payload:
            changes[name] = payload

    # Fill gates only when the user has not configured any.  Never override.
    cfg = _load_json(root, ".harness/config.json")
    if cfg and not cfg.get("gates"):
        proposed = build_analysis(root)["profile"].get("gates", [])
        if proposed:
            cfg["gates"] = proposed
            changes[".harness/config.json"] = encoded(cfg)

    changed = sorted(changes)
    backup_id = None
    if changes and not dry_run:
        backup_id = apply(root, changes)
    return {"dry_run": dry_run, "changed": changed, "backup_id": backup_id,
            "input_digest": build_analysis(root)["profile"]["input_digest"],
            "profile_path": PROFILE}
