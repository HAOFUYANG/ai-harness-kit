"""Read-only, evidence-first project analysis for the harness scaffold.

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
from .content import ANALYSIS_TOPICS, ROLE_TOPICS
from .storage import apply, encoded, read_bytes

ANALYSIS_VERSION = 1
ANALYSIS_DIR = ".harness/analysis"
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
_ROLE_BY_DIR = {
    "api": "backend", "server": "backend", "store": "backend", "stores": "frontend",
    "router": "frontend", "routes": "frontend", "views": "frontend",
    "pages": "frontend", "components": "frontend", "composables": "frontend",
    "layouts": "frontend", "styles": "frontend", "assets": "frontend",
    "utils": "frontend", "types": "frontend", "hooks": "frontend",
    "models": "backend", "services": "backend", "tests": "qa", "test": "qa",
    "mock": "frontend", "mocks": "qa", "docs": "architect",
    "deploy": "devops", ".github": "devops", "scripts": "devops",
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


def _modules(root: Path) -> list[dict[str, str]]:
    modules: list[dict[str, str]] = []
    for base in ("src", "apps", "packages"):
        root_dir = root / base
        if not root_dir.is_dir() or root_dir.is_symlink():
            continue
        try:
            children = sorted(p for p in root_dir.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith("."))
        except OSError:
            continue
        for child in children[:80]:
            rel = child.relative_to(root).as_posix()
            role = _ROLE_BY_DIR.get(child.name, "module")
            modules.append({"path": rel, "role": role})
    if not modules:
        for name in ("docs", "tests", "test", "scripts"):
            if (root / name).is_dir():
                modules.append({"path": name, "role": _ROLE_BY_DIR.get(name, "module")})
    return modules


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
    """Public helper for doctor: does the stored analysis still match inputs?"""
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


def build_analysis(root: Path) -> dict[str, Any]:
    """Return profile + human documents + generated project.md, without writing."""
    root = Path(root)
    pkg = _load_json(root, "package.json")
    node = _detect_node(root, pkg)
    stacks = list(node["stacks"]) if node else []
    stacks.extend(_simple_other_stacks(root))
    runtime: dict[str, Any] = {}
    commands: dict[str, Any] = {}
    gates: list[dict[str, Any]] = []
    excluded_scripts: list[str] = []
    if node:
        runtime.update(node["runtime"])
        commands.update(node["commands"])
        gates = node["gates"]
        excluded_scripts = node["excluded_scripts"]
    if not stacks:
        # still show an honest unknown stack in the docs
        stacks = []
    pm = node["package_manager"] if node else None
    modules = _modules(root)

    gaps: list[dict[str, Any]] = []
    if not gates:
        gaps.append({"id": "G-001", "kind": "no-gates", "severity": "warning",
                     "detail": "未发现可用的候选质量门禁；check/loop/finish 无法通过。"})
    if not any(name == "test" for name in [g["name"] for g in gates]):
        gaps.append({"id": "G-002", "kind": "missing-test", "severity": "warning",
                     "detail": "未发现 test 脚本或可确认的测试命令；不要宣称已有自动化测试。"})
    if not (root / ".git").exists():
        gaps.append({"id": "G-003", "kind": "no-git", "severity": "info",
                     "detail": "当前目录没有 .git；无法使用 git diff/commit 作为完整证据链。"})
    if gates:
        gaps.append({"id": "G-004", "kind": "gates-unverified", "severity": "info",
                     "detail": "gates 仅从配置解析为 candidate，尚未在本机实际运行验证。"})

    risks: list[dict[str, Any]] = []
    for script in excluded_scripts:
        risks.append({"kind": "mutating-script", "severity": "warning",
                      "detail": f"脚本 `{script}` 含 --fix/--write，可能修改源码；未作为 gate。"})
    if not (root / ".git").exists():
        risks.append({"kind": "no-git", "severity": "info",
                      "detail": "没有 .git，无法用 commit/diff 追溯变更。"})
    for index, risk in enumerate(risks, 1):
        risk["id"] = f"R-{index:03d}"

    unknowns: list[dict[str, Any]] = [
        {"id": "U-001", "question": "真实模块依赖方向尚未静态分析；architecture.md 只映射目录。",
         "source": "architecture"},
    ]
    if modules:
        unknowns.append({"id": "U-002", "question": "各目录的长期所有权（CODEOWNERS 等）未提供。",
                         "source": "ownership"})

    # File/config conventions are evidence, not guesses.
    config_names = ("tsconfig.json", "eslint.config.ts", "eslint.config.js", "eslint.config.mjs",
                    ".prettierrc", ".prettierrc.json", ".prettierrc.yaml", ".prettierrc.yml",
                    ".editorconfig", "stylelint.config.cjs", "stylelint.config.js", "vite.config.ts",
                    "vite.config.js", "uno.config.ts", "tailwind.config.ts", ".husky")
    configs = _file_names(root, config_names) + (["husky"] if (root / ".husky").is_dir() else [])
    # `<script setup lang="ts">` prevalence (inferred, not a requirement).
    setup_ts = 0
    vue_files = 0
    src = root / "src"
    if src.is_dir():
        for parent, dirs, files in os.walk(src, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in _IGNORED_DIRS and not (Path(parent) / d).is_symlink())
            for name in files:
                if name.endswith(".vue"):
                    vue_files += 1
                    text = _read_text(root, Path(parent, name).relative_to(root).as_posix(), 80_000)
                    if re.search(r"<script\s+setup\s+lang=[\"']ts[\"']", text):
                        setup_ts += 1

    # documents index is built before profile so both agree.
    docs: list[dict[str, Any]] = []
    try:
        from .definitions import load_catalog
        role_topics = {rid: value.get("context_topics", [])
                       for rid, value in load_catalog(root)["roles"].items()}
    except (OSError, ValueError, TypeError):
        role_topics = dict(ROLE_TOPICS)
    for topic in ANALYSIS_TOPICS:
        load_for = sorted(role for role, topics in role_topics.items() if topic in topics)
        docs.append({"topic": topic, "path": f"{ANALYSIS_DIR}/{topic}.md", "load_for": load_for})

    profile: dict[str, Any] = {
        "schema_version": 1,
        "analysis_version": ANALYSIS_VERSION,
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
        "modules": modules,
        "commands": commands,
        "gates": gates,
        "gaps": gaps,
        "risks": risks,
        "unknowns": unknowns,
        "detected_configs": configs,
        "facts": [],
        "documents": docs,
    }
    profile["facts"] = _facts(profile)

    def header(topic: str) -> str:
        return (f"# {topic}\n\n"
                "> 由 `.harness/analyze` 生成。机器事实以 `profile.json` 为准；"
                "本文件是便于阅读的摘要。没有证据的地方不要当成事实。\n\n")

    project = profile["project"]
    runtime_line = ", ".join(f"{k}={v}" for k, v in runtime.items() if v) or "（未发现）"
    stack_lines = "\n".join(
        f"- {s['name']} `{s.get('declared') or '未声明版本'}` — {s.get('source')}" for s in stacks
    ) or "- （未识别到已知技术栈）"
    gate_lines = "\n".join(
        f"- `{g['name']}`: `{' '.join(g['argv'])}` — {g['argv'] and g.get('source','')} "
        f"（{g.get('status','candidate')}）" for g in gates
    ) or "- 无可用候选 gate"
    gap_lines = "\n".join(f"- [{g['id']}] {g['detail']}" for g in gaps) or "- 暂无"
    risk_lines = "\n".join(f"- [{r['id']}] {r['detail']}" for r in risks) or "- 暂无"
    unknown_lines = "\n".join(f"- [{u['id']}] {u['question']}" for u in unknowns) or "- 暂无"
    module_lines = "\n".join(f"- `{m['path']}` — {m['role']}" for m in modules) or "- （未发现可识别的模块目录）"

    docs_text: dict[str, str] = {}
    docs_text["overview.md"] = header("Overview") + (
        f"- **项目**：{project['name']} {project.get('version') or ''}\n"
        f"- **类型**：{', '.join(project.get('kind') or [])}\n"
        f"- **技术栈**：{', '.join(s['name'] for s in stacks) or '未识别'}\n"
        f"- **语言**：{', '.join(profile['languages']) or '未识别'}\n"
        f"- **运行时**：{runtime_line}\n"
        f"- **License**：{project.get('license') or '未识别'}\n"
        f"- **Git**：{'有' if project['git'] else '无（无法用 git 证据）'}\n\n"
        "## 主要技术栈\n\n" + stack_lines + "\n\n"
        "## 模块（仅目录映射）\n\n" + module_lines + "\n\n"
        "## 如何继续\n\n"
        "1. 先读 `project.md` 和 `profile.json`。\n"
        "2. 根据 `analysis/index.json` 只读当前角色相关的 topic。\n"
        "3. 任何未验证的命令都是 candidate；不要把它说成已经通过。\n"
    )
    docs_text["architecture.md"] = header("Architecture") + (
        "## 目录 / 模块映射\n\n" + module_lines + "\n\n"
        "> 这是目录推断，不包含静态依赖图。真实调用关系需读代码或接入 repo-wiki。\n\n"
        "## 入口与构建线索\n\n"
        + "\n".join(f"- `{name}`" for name in (["package.json"] if pkg else []))
        + "\n\n## 未知\n\n" + unknown_lines + "\n"
    )
    conv_lines = "\n".join(f"- `{c}`" for c in configs) or "- 未发现常见配置文件"
    setup_line = (f"- 在 {vue_files} 个 `.vue` 文件中，{setup_ts} 个使用 `<script setup lang=\"ts\">`（inferred，不是硬性规定）\n"
                  if vue_files else "")
    docs_text["conventions.md"] = header("Conventions") + (
        "## 已发现的配置文件\n\n" + conv_lines + "\n\n"
        "## 可推断的代码约定\n\n" + setup_line +
        "- 不要从文件存在推断规则内容；实际 lint/format/type 规则以配置文件为准。\n"
        "- 请把确认过的项目规范写进 `.harness/analysis/notes.md` 或 `project.md` 人工区。\n"
    )
    docs_text["quality.md"] = header("Quality") + (
        "## 常用命令（来自配置）\n\n"
        + ("\n".join(f"- `{k}`: `{' '.join(v)}`" for k, v in commands.items()
                     if isinstance(v, list) and v and k != "scripts") or "- 无")
        + "\n\n## 候选 Gates\n\n" + gate_lines + "\n\n"
        "> 状态 `candidate` 表示来自配置解析，尚未实际运行验证。check 会运行真正的 gate 并留下证据。\n\n"
        "## 缺口\n\n" + gap_lines + "\n\n"
        "## 风险\n\n" + risk_lines + "\n"
    )
    role_paths: dict[str, list[str]] = {}
    for item in modules:
        role = item["role"]
        role_paths.setdefault(role, []).append(item["path"])
    ownership_lines = "\n".join(
        f"- **{role}**：{', '.join('`'+p+'`' for p in paths)}（目录推断，约定不是权限隔离）"
        for role, paths in sorted(role_paths.items()) if role in {"frontend", "backend", "qa", "architect", "devops"}
    ) or "- 无明确模块所有权；按任务 brief 的 scope 分配。"
    docs_text["ownership.md"] = header("Ownership") + (
        "以下仅依据目录名做的**角色 suggestions**，不代表已获授权：\n\n" + ownership_lines + "\n\n"
        "- `reviewer`：默认只读全仓，不代表可以改文件。\n"
        "- 真实允许操作的 scope 由当前任务 brief / 人工确认决定。\n"
    )
    docs_text["risks.md"] = header("Risks") + (
        "## Gaps\n\n" + gap_lines + "\n\n## Risks\n\n" + risk_lines +
        "\n\n## Unknowns\n\n" + unknown_lines + "\n"
    )
    docs_text["glossary.md"] = header("Glossary") + (
        "（待项目负责人补充术语；自动分析不应编造业务含义。）\n\n"
        "| 术语 | 含义 | 来源 |\n|---|---|---|\n"
    )

    index = {
        "schema_version": 1,
        "input_digest": profile["input_digest"],
        "documents": docs,
    }

    # Machine-readable project entry.  It deliberately stays readable by humans.
    tech = " · ".join(f"{s['name']} {s.get('declared') or ''}".strip() for s in stacks[:12]) or "（未识别）"
    gates_show = "\n".join(
        f"- `{g['name']}`: `{' '.join(g['argv'])}`（candidate）" for g in gates
    ) or "- 未配置候选 gate"
    project_md = f"""# 项目上下文（ai-harness-kit 自动摘要）

> 本文件是可人工维护的一页入口；详细事实在 `profile.json` 与 `analysis/`。
> 自动快照 `input_digest`：`{profile['input_digest']}`。
> 命令是否通过仍须看 `check/runs` 的真实证据，不要只看本页。

## 项目

- **名称**：{project['name']} {project.get('version') or ''}
- **类型**：{', '.join(project.get('kind') or [])}
- **技术栈**：{tech}
- **运行时**：{runtime_line}
- **Git**：{'有' if project['git'] else '无'}

## 常用命令 / 候选门禁

{gates_show}

## 缺口（先别假装它们已解决）

{gap_lines}

## 阅读顺序

`.harness/CONTRACT.md` → 本文件 → `profile.json` → `analysis/index.json` → 当前任务文件。

## 人工补充区（自动分析不覆盖）

- 项目硬规则 / 团队约定：
- 目录所有权：
- 其它：
"""
    files = {f"{ANALYSIS_DIR}/{name}": text.encode() for name, text in docs_text.items()}
    files[f"{ANALYSIS_DIR}/index.json"] = encoded(index)
    files[f"{ANALYSIS_DIR}/notes.md"] = ("# 人工备注\n\n"
                                         "（这里写项目特有、经确认的补充；自动分析不会覆盖本文件。）\n").encode()
    return {"profile": profile, "files": files, "project_md": project_md,
            "index": index}


PROJECT_MD_START = "# 项目上下文（ai-harness-kit 自动摘要）"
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
    """Return desired generated files, deciding what may be replaced.

    ``analysis/*.md`` except ``notes.md`` and ``profile.json`` are regenerable.
    ``project.md`` is refreshed only when it is missing, still the old 0.3.x
    template, or structurally an auto-generated page (its human appendix below
    PROJECT_MANUAL_HEADING is preserved).
    """
    data = build_analysis(root)
    desired: dict[str, bytes] = {}
    for name, payload in data["files"].items():
        if name.endswith("/notes.md") and read_bytes(root, name) is not None:
            continue
        if not refresh and read_bytes(root, name) is not None:
            continue
        desired[name] = payload
    desired[PROFILE] = encoded(data["profile"])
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
