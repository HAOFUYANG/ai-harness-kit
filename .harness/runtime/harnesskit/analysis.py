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
import shutil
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
    ".git", ".harness", ".opencode",
    "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".hypothesis", "dist", "build", ".next", "coverage",
    ".tox", ".nox", ".eggs", ".cache", ".turbo", ".parcel-cache", ".angular",
    ".nuxt", ".output", ".svelte-kit", "htmlcov", "out", ".gradle",
    ".idea", "target",
}
_IGNORED_ROOT_FILES = {"AGENTS.md", "opencode.jsonc", ".DS_Store"}
_IGNORED_NAMES = {".DS_Store"}
_DIGEST_CONTENT_NAMES = {
    "package.json", "package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml",
    "pnpm-workspace.yaml", "yarn.lock", "bun.lock", "bun.lockb",
    "pyproject.toml", "setup.py", "setup.cfg", "Pipfile", "Pipfile.lock",
    "uv.lock", "poetry.lock", "tox.ini", "noxfile.py", "ruff.toml", ".ruff.toml",
    "mypy.ini", ".mypy.ini", "pyrightconfig.json", "pytest.ini", "conftest.py",
    "pom.xml", "build.gradle", "build.gradle.kts", "gradle.properties",
    "settings.gradle", "settings.gradle.kts", "gradlew", "gradlew.bat",
    "mvnw", "mvnw.cmd", "go.mod", "Cargo.toml",
    "LICENSE", "LICENSE.md", "LICENSE.txt",
    "tsconfig.json", "eslint.config.ts", "eslint.config.js", "eslint.config.mjs",
    ".prettierrc", ".prettierrc.json", ".prettierrc.yaml", ".prettierrc.yml",
    ".editorconfig", "stylelint.config.cjs", "stylelint.config.js",
    "vite.config.ts", "vite.config.js", "uno.config.ts", "tailwind.config.ts",
}


def _digest_content(relative: str, name: str) -> bool:
    if name in _DIGEST_CONTENT_NAMES:
        return True
    if name.startswith("tsconfig.") and name.endswith(".json"):
        return True
    if name.startswith("requirements") and name.endswith(".txt"):
        return True
    if relative.startswith("requirements/") and name.endswith(".txt"):
        return True
    return relative == "tests/conftest.py"

_TECH = {
    "vue": "Vue", "react": "React", "react-dom": "React", "next": "Next.js", "nuxt": "Nuxt",
    "vite": "Vite", "typescript": "TypeScript", "element-plus": "Element Plus",
    "pinia": "Pinia", "vue-router": "Vue Router", "axios": "Axios",
    "unocss": "UnoCSS", "tailwindcss": "Tailwind CSS", "vitest": "Vitest",
    "playwright": "Playwright", "cypress": "Cypress", "eslint": "ESLint",
    "prettier": "Prettier", "stylelint": "Stylelint", "jest": "Jest",
    "@vue/test-utils": "Vue Test Utils", "@angular/core": "Angular",
    "svelte": "Svelte", "@sveltejs/kit": "SvelteKit", "astro": "Astro",
    "solid-js": "SolidJS", "preact": "Preact", "@nestjs/core": "NestJS",
    "@nestjs/common": "NestJS", "express": "Express", "fastify": "Fastify",
    "koa": "Koa", "hono": "Hono", "prisma": "Prisma",
}
_EXT_LANG = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".vue": "Vue", ".js": "JavaScript",
    ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".py": "Python", ".java": "Java", ".go": "Go", ".rs": "Rust",
    ".css": "CSS", ".scss": "CSS", ".less": "CSS", ".html": "HTML",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
}

GATE_STAGES = ("compile", "typecheck", "lint", "style", "format", "test",
               "integration", "e2e", "build", "generic")
CHECKABLE_STAGES = tuple(stage for stage in GATE_STAGES if stage != "build")
NON_RUNNABLE_STAGES = ("build",)
STAGE_ORDER = {stage: index for index, stage in enumerate(
    ("compile", "typecheck", "lint", "style", "format", "test", "integration", "e2e", "generic", "build"))}
DEFAULT_STAGE_TIMEOUTS = {
    "compile": 180, "typecheck": 180, "lint": 180, "style": 180, "format": 180,
    "test": 300, "integration": 600, "e2e": 600, "build": 600, "generic": 300,
}


def default_gate_timeout(stage: str) -> int:
    return DEFAULT_STAGE_TIMEOUTS.get(stage, 300)


def _gate(name: str, argv: list[str], stage: str, *, source: str | None = None,
          cwd: str = ".", timeout: int | None = None) -> dict[str, Any]:
    return {
        "name": name, "argv": list(argv),
        "timeout_seconds": timeout if timeout is not None else default_gate_timeout(stage),
        "stage": stage, "cwd": cwd, "source": source, "status": "candidate",
    }


_FRONTEND_FRAMEWORK_DEPS = {
    "vue", "react", "react-dom", "@angular/core", "svelte", "@sveltejs/kit",
    "astro", "solid-js", "preact", "next", "nuxt",
}
_BACKEND_FRAMEWORK_DEPS = {
    "@nestjs/core", "@nestjs/common", "express", "fastify", "koa", "hono",
    "@hapi/hapi", "@adonisjs/core", "@trpc/server", "egg",
}
_FRONTEND_SCRIPT_STAGES = ("typecheck", "lint", "style", "format")
_BACKEND_SCRIPT_STAGES = ("typecheck", "lint", "style", "format", "test",
                          "integration", "e2e")
_NODE_SCRIPT_CANDIDATES = {
    "typecheck": ("type-check", "typecheck", "check:types", "types"),
    "lint": ("lint:check", "lint"),
    "style": ("style:check", "style"),
    "format": ("format:check",),
    "test": ("test:unit", "test:run", "test"),
    "integration": ("test:integration", "test:int", "integration"),
    "e2e": ("test:e2e", "e2e"),
}
_JAVA_EXTS = (".java", ".kt", ".kts", ".groovy")
_PYTHON_MARKERS = ("pyproject.toml", "setup.py", "setup.cfg", "Pipfile",
                   "tox.ini", "noxfile.py")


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
                       ("bun", "bun.lockb"), ("bun", "bun.lock"),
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


def _is_watch_script(command: str) -> bool:
    for token in command.replace("&", " ").split():
        if token in ("--watch", "--watchAll"):
            return True
        if token.startswith("--watch=") and token != "--watch=false":
            return True
        if token.startswith("--watchAll=") and token != "--watchAll=false":
            return True
    return False


def _needs_vitest_run(command: str) -> bool:
    tokens = [Path(token).name for token in command.split()]
    return "vitest" in tokens and "run" not in tokens and "--run" not in tokens


def _node_gates(scripts: dict[str, str], pm: str, *, frontend_only: bool = False,
                deps: dict[str, str] | None = None) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    gates: list[dict[str, Any]] = []
    excluded: list[str] = []
    notes: list[str] = []
    stages = _FRONTEND_SCRIPT_STAGES if frontend_only else _BACKEND_SCRIPT_STAGES
    for stage in stages:
        for script in _NODE_SCRIPT_CANDIDATES[stage]:
            command = scripts.get(script)
            if command is None:
                continue
            if _is_mutating_script(command):
                excluded.append(script)
                continue
            if _is_watch_script(command):
                notes.append(f"脚本 `{script}` 含 --watch 类参数，已跳过（避免常驻进程）")
                continue
            if stage == "e2e" and deps is not None:
                has_tool = any(name in deps for name in ("playwright", "cypress", "@playwright/test"))
                if not has_tool and not re.search(r"playwright|cypress", command, re.I):
                    continue
            argv = [pm, "run", script]
            if stage == "test" and pm in ("npm", "pnpm", "bun") and _needs_vitest_run(command):
                argv += ["--", "--run"]
            gates.append(_gate(stage, argv, stage, source=f"package.json#scripts.{script}"))
            break
    # Also make sure a known destructive script is not silently recommended.
    for script, command in scripts.items():
        if _is_mutating_script(command) and script not in excluded:
            excluded.append(script)
    if "build" in scripts:
        notes.append("检测到 build 脚本，但 build 不参与自动验证")
    if frontend_only:
        present = [script for stage in ("test", "integration", "e2e")
                   for script in _NODE_SCRIPT_CANDIDATES[stage] if script in scripts]
        if present:
            notes.append("前端项目暂不生成单测/E2E 门禁；检测到脚本："
                         + "、".join(dict.fromkeys(present)))
        else:
            notes.append("前端项目仅生成静态检查门禁（typecheck/lint/style/format）；暂不生成单测/E2E/build")
    return gates, sorted(set(excluded)), list(dict.fromkeys(notes))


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
    frontend = bool(set(deps) & _FRONTEND_FRAMEWORK_DEPS)
    if not frontend and "vite" in deps:
        frontend = True
    backend = bool(set(deps) & _BACKEND_FRAMEWORK_DEPS)
    if frontend and backend:
        node_kind = "fullstack"
    elif frontend:
        node_kind = "frontend"
    elif backend:
        node_kind = "backend"
    else:
        node_kind = "node"
    gates, excluded, notes = _node_gates(
        scripts, pm, frontend_only=node_kind == "frontend", deps=deps
    )
    runtime = {"node": (pkg.get("engines") or {}).get("node") if isinstance(pkg.get("engines"), dict) else None,
               "package_manager": pm_spec}
    return {"stacks": stacks, "runtime": runtime, "commands": _node_commands(scripts, pm),
            "gates": gates, "excluded_scripts": excluded, "package_manager": pm,
            "node_kind": node_kind, "notes": notes, "scripts": scripts,
            "ecosystem": "node"}


def _gate_commands(gates: list[dict[str, Any]]) -> dict[str, Any]:
    return {gate["name"]: list(gate["argv"]) for gate in gates}


def _merge_commands(target: dict[str, Any], extra: dict[str, Any], ecosystem: str) -> None:
    for key, value in extra.items():
        if key in target and target[key] != value:
            target[f"{ecosystem}_{key}"] = value
        else:
            target[key] = value


def _has_java_tests(root: Path) -> bool:
    folder = root / "src/test"
    if not folder.is_dir():
        return False
    for parent, dirs, files in os.walk(folder, followlinks=False):
        dirs[:] = [d for d in sorted(dirs) if d not in _IGNORED_DIRS and not (Path(parent) / d).is_symlink()]
        if any(Path(name).suffix in _JAVA_EXTS for name in files):
            return True
    return False


def _java_runner(root: Path, kind: str, *, platform: str | None = None,
                 which=None) -> tuple[list[str] | None, str | None]:
    platform = os.name if platform is None else platform
    which = shutil.which if which is None else which
    if kind == "maven":
        if platform == "nt":
            for name in ("mvnw.cmd", "mvnw.bat"):
                if (root / name).is_file():
                    return [name], "wrapper"
        else:
            wrapper = root / "mvnw"
            if wrapper.is_file() and os.access(wrapper, os.X_OK):
                return ["./mvnw"], "wrapper"
        found = which("mvn")
        return ([found], "path") if found else (None, None)
    if platform == "nt":
        for name in ("gradlew.bat", "gradlew.cmd"):
            if (root / name).is_file():
                return [name], "wrapper"
    else:
        wrapper = root / "gradlew"
        if wrapper.is_file() and os.access(wrapper, os.X_OK):
            return ["./gradlew"], "wrapper"
    found = which("gradle")
    return ([found], "path") if found else (None, None)


def _detect_java(root: Path) -> dict[str, Any] | None:
    pom = root / "pom.xml"
    gradle_name = next(
        (name for name in ("build.gradle", "build.gradle.kts") if (root / name).is_file()), None
    )
    if not pom.is_file() and gradle_name is None:
        return None
    kind = "maven" if pom.is_file() else "gradle"
    source_file = "pom.xml" if kind == "maven" else gradle_name
    stack = {"id": "java", "name": "Java", "declared": None, "source": source_file}
    runner, runner_source = _java_runner(root, kind)
    gates: list[dict[str, Any]] = []
    notes: list[str] = []
    if runner is None:
        tool = "mvn" if kind == "maven" else "gradle"
        notes.append(f"检测到 {kind} 项目，但未找到可执行 wrapper 或 PATH 中的 {tool}；未生成 Java 门禁")
    else:
        text = _read_text(root, source_file, 400_000)
        if kind == "maven":
            base = [*runner, "-B", "-q"]
            gates.append(_gate("compile", [*base, "test-compile"], "compile",
                               source=f"{source_file}#test-compile"))
            if "maven-checkstyle-plugin" in text:
                gates.append(_gate("checkstyle", [*base, "checkstyle:check"], "lint",
                                   source=f"{source_file}#maven-checkstyle-plugin"))
            if "spotless-maven-plugin" in text:
                gates.append(_gate("spotless", [*base, "spotless:check"], "lint",
                                   source=f"{source_file}#spotless-maven-plugin"))
            if _has_java_tests(root):
                gates.append(_gate("test", [*base, "test"], "test", source="src/test"))
            else:
                notes.append("未发现 Java 测试源码（src/test）；未生成 test 门禁")
            if "maven-failsafe-plugin" in text:
                gates.append(_gate("integration", [*base, "verify"], "integration",
                                   source=f"{source_file}#maven-failsafe-plugin"))
        else:
            base = [*runner, "--console=plain"]
            gates.append(_gate("compile", [*base, "testClasses"], "compile",
                               source=f"{source_file}#testClasses"))
            if re.search(r"com\.diffplug\.spotless|\bspotless(?:Check|Apply)\b", text):
                gates.append(_gate("spotless", [*base, "spotlessCheck"], "lint",
                                   source=f"{source_file}#spotless"))
            if (re.search(r"(?m)^\s*(?:id\s*\(?\s*['\"]checkstyle['\"]|apply\s+plugin:\s*['\"]checkstyle['\"]|\bcheckstyle\s*\{)", text)
                    or "checkstyleMain" in text):
                gates.append(_gate("checkstyle", [*base, "checkstyleMain"], "lint",
                                   source=f"{source_file}#checkstyle"))
            if _has_java_tests(root):
                gates.append(_gate("test", [*base, "test"], "test", source="src/test"))
            else:
                notes.append("未发现 Java 测试源码（src/test）；未生成 test 门禁")
            if re.search(r"\bintegrationTest\b", text):
                gates.append(_gate("integration", [*base, "integrationTest"], "integration",
                                   source=f"{source_file}#integrationTest"))
    runtime = {"java_build_tool": kind, "java_runner": runner_source or "missing"}
    return {"stack": stack, "runtime": runtime, "commands": _gate_commands(gates),
            "gates": gates, "notes": notes, "ecosystem": "java"}


def _has_section(text: str, section: str, include_children: bool = False) -> bool:
    suffix = r"(?:\.[^\]\s]+)?" if include_children else ""
    pattern = r"(?m)^\s*\[\s*" + re.escape(section) + suffix + r"\s*\]\s*(?:#.*)?$"
    return re.search(pattern, text) is not None


def _bracket_block(text: str, start: int) -> tuple[str, int]:
    if start < 0 or start >= len(text) or text[start] != "[":
        return "", start
    depth = 0
    quote = None
    escaped = False
    for index in range(start, min(len(text), start + 50_000)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return text[start:index + 1], index + 1
    return text[start:], len(text)


def _normalize_requirement(value: str) -> str:
    value = value.strip()
    if not value or value.startswith("-"):
        return ""
    match = re.match(r"([A-Za-z0-9][A-Za-z0-9_.\-]*)", value)
    return match.group(1).lower() if match else ""


def _pyproject_dependencies(text: str) -> set[str]:
    names: set[str] = set()
    for match in re.finditer(r"(?m)^\s*(?:dependencies|requires)\s*=\s*\[", text):
        block, _ = _bracket_block(text, text.find("[", match.start()))
        for spec in re.findall(r"[\"']([^\"']+)[\"']", block):
            name = _normalize_requirement(spec)
            if name:
                names.add(name)
    current = ""
    for line in text.splitlines():
        header = re.match(r"^\s*\[([^\[\]]+)\]\s*$", line)
        if header:
            current = header.group(1).strip()
            continue
        if not current or "dependenc" not in current:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, rest = stripped.partition("=")
        if "[" in rest:
            block, _ = _bracket_block(rest, rest.index("["))
            for spec in re.findall(r"[\"']([^\"']+)[\"']", block):
                name = _normalize_requirement(spec)
                if name:
                    names.add(name)
        else:
            key_name = key.strip().strip("'\"").lower()
            if re.fullmatch(r"[a-z0-9][a-z0-9_.\-]*", key_name):
                names.add(key_name)
    return names


def _requirements_dependencies(root: Path) -> set[str]:
    names: set[str] = set()
    files = [path for path in sorted(root.glob("requirements*.txt")) if path.is_file()]
    req_dir = root / "requirements"
    if req_dir.is_dir():
        files += [path for path in sorted(req_dir.glob("*.txt")) if path.is_file()]
    for path in files:
        relative = path.relative_to(root).as_posix()
        for raw in _read_text(root, relative, 400_000).splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or line.startswith("-"):
                continue
            match = re.match(r"([A-Za-z0-9][A-Za-z0-9_.\-]*)", line)
            if match:
                names.add(match.group(1).lower())
    return names


def _pipfile_dependencies(text: str) -> set[str]:
    names: set[str] = set()
    current = ""
    for line in text.splitlines():
        header = re.match(r"^\s*\[([^\[\]]+)\]\s*$", line)
        if header:
            current = header.group(1).strip()
            continue
        if current in ("packages", "dev-packages"):
            match = re.match(r"^\s*[\"']?([A-Za-z0-9][A-Za-z0-9_.\-]*)[\"']?\s*=", line)
            if match:
                names.add(match.group(1).lower())
    return names


def _setup_cfg_dependencies(text: str) -> set[str]:
    names: set[str] = set()
    capture = False
    for raw in text.splitlines():
        if re.match(r"^\s*\[", raw):
            capture = False
            continue
        if re.match(r"^\s*install_requires\s*=", raw):
            capture = True
            rest = raw.split("=", 1)[1].strip()
            if rest:
                name = _normalize_requirement(rest)
                if name:
                    names.add(name)
            continue
        if capture:
            if raw.startswith((" ", "\t")):
                value = raw.strip()
                if value:
                    name = _normalize_requirement(value)
                    if name:
                        names.add(name)
            elif raw.strip():
                capture = False
    return names


def _python_runner(root: Path, pyproject_text: str, *, platform: str | None = None) -> dict[str, Any]:
    platform = os.name if platform is None else platform
    if (root / "uv.lock").is_file() or _has_section(pyproject_text, "tool.uv", True):
        return {"kind": "uv", "python": None, "label": "uv"}
    if (root / "poetry.lock").is_file() or _has_section(pyproject_text, "tool.poetry", True):
        return {"kind": "poetry", "python": None, "label": "poetry"}
    if platform == "nt":
        candidates = (".venv/Scripts/python.exe", "venv/Scripts/python.exe")
    else:
        candidates = (".venv/bin/python", "venv/bin/python")
    for candidate in candidates:
        if (root / candidate).is_file():
            return {"kind": "python", "python": candidate, "label": candidate}
    python = "python" if platform == "nt" else "python3"
    return {"kind": "python", "python": python, "label": python}


def _py_tool_argv(runner: dict[str, Any], tool: str, *args: str) -> list[str]:
    if runner["kind"] in ("uv", "poetry"):
        return [runner["kind"], "run", tool, *args]
    return [runner["python"], "-m", tool, *args]


def _py_module_argv(runner: dict[str, Any], module: str, *args: str) -> list[str]:
    if runner["kind"] in ("uv", "poetry"):
        return [runner["kind"], "run", "python", "-m", module, *args]
    return [runner["python"], "-m", module, *args]


def _python_targets(root: Path) -> list[str]:
    if (root / "src").is_dir():
        return ["src"]
    packages = sorted(
        child.name for child in root.iterdir()
        if child.is_dir() and child.name not in _IGNORED_DIRS
        and (child / "__init__.py").is_file()
    )
    return packages or ["."]


def _python_has_tests(root: Path) -> str | None:
    for folder_name in ("tests", "test"):
        folder = root / folder_name
        if not folder.is_dir():
            continue
        for parent, dirs, files in os.walk(folder, followlinks=False):
            dirs[:] = [d for d in sorted(dirs)
                       if d not in _IGNORED_DIRS and not (Path(parent) / d).is_symlink()]
            if any(name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))
                   for name in files):
                return folder_name
    if any(child.is_file() and child.suffix == ".py"
           and (child.name.startswith("test_") or child.name.endswith("_test.py"))
           for child in root.iterdir()):
        return "."
    return None


def _mentions_command(root: Path, needle: str) -> bool:
    for name in ("Makefile", "makefile", "justfile", "Justfile",
                 ".pre-commit-config.yaml", "tox.ini", "noxfile.py"):
        if needle in _read_text(root, name, 200_000):
            return True
    return False


def _detect_python(root: Path) -> dict[str, Any] | None:
    markers = [name for name in _PYTHON_MARKERS if (root / name).is_file()]
    if any(path.is_file() for path in root.glob("requirements*.txt")):
        markers.insert(0 if not markers else len(markers), "requirements.txt")
    if not markers:
        return None
    pyproject = _read_text(root, "pyproject.toml", 400_000)
    setup_cfg = _read_text(root, "setup.cfg", 400_000)
    deps: set[str] = set()
    deps |= _pyproject_dependencies(pyproject)
    deps |= _requirements_dependencies(root)
    deps |= _pipfile_dependencies(_read_text(root, "Pipfile", 400_000))
    deps |= _setup_cfg_dependencies(setup_cfg)
    runner = _python_runner(root, pyproject)
    gates: list[dict[str, Any]] = []
    notes: list[str] = []
    targets = _python_targets(root)
    gates.append(_gate("compile", _py_module_argv(runner, "compileall", "-q", *targets),
                       "compile", source="python#compileall"))
    ruff = (_has_section(pyproject, "tool.ruff", True)
            or (root / "ruff.toml").is_file() or (root / ".ruff.toml").is_file()
            or "ruff" in deps)
    if ruff:
        gates.append(_gate("lint", _py_tool_argv(runner, "ruff", "check", "."),
                           "lint", source="ruff"))
        if _has_section(pyproject, "tool.ruff.format") or _mentions_command(root, "ruff format"):
            gates.append(_gate("format", _py_tool_argv(runner, "ruff", "format", "--check", "."),
                               "format", source="ruff#format"))
    mypy = (_has_section(pyproject, "tool.mypy", True)
            or (root / "mypy.ini").is_file() or (root / ".mypy.ini").is_file()
            or _has_section(setup_cfg, "mypy", True) or "mypy" in deps)
    pyright = (_has_section(pyproject, "tool.pyright", True)
               or (root / "pyrightconfig.json").is_file() or "pyright" in deps)
    if mypy:
        gates.append(_gate("typecheck", _py_tool_argv(runner, "mypy", "."),
                           "typecheck", source="mypy"))
    elif pyright:
        gates.append(_gate("typecheck", _py_tool_argv(runner, "pyright"),
                           "typecheck", source="pyright"))
    if mypy and pyright:
        notes.append("同时检测到 mypy 与 pyright，typecheck 优先使用 mypy")
    test_location = _python_has_tests(root)
    pytest_requested = (
        _has_section(pyproject, "tool.pytest.ini_options")
        or (root / "pytest.ini").is_file()
        or _has_section(setup_cfg, "tool:pytest")
        or _has_section(_read_text(root, "tox.ini", 200_000), "pytest")
        or "pytest" in deps
        or (root / "conftest.py").is_file()
        or (root / "tests" / "conftest.py").is_file()
    )
    if test_location and pytest_requested:
        gates.append(_gate("test", _py_tool_argv(runner, "pytest", "-q"),
                           "test", source="pytest"))
    elif test_location:
        gates.append(_gate("test", _py_module_argv(
            runner, "unittest", "discover", "-s", test_location, "-q"), "test", source="unittest"))
        notes.append("未检测到 pytest 配置/依赖，使用 unittest discover 作为 test 门禁")
    elif pytest_requested:
        notes.append("检测到 pytest 配置/依赖，但未发现测试文件；未生成 test 门禁")
    else:
        notes.append("未发现 Python 测试文件（tests/ 或 test_*.py）；未生成 test 门禁")
    requires = re.search(r"requires-python\s*=\s*[\"']([^\"']+)[\"']", pyproject)
    source = "pyproject.toml" if "pyproject.toml" in markers else markers[0]
    stack = {"id": "python", "name": "Python",
             "declared": requires.group(1) if requires else None, "source": source}
    runtime = {"python": requires.group(1) if requires else None,
               "python_runner": runner["label"]}
    return {"stack": stack, "runtime": runtime, "commands": _gate_commands(gates),
            "gates": gates, "notes": notes, "ecosystem": "python"}


def _simple_other_stacks(root: Path) -> list[dict[str, Any]]:
    """Small detectors for ecosystems without automatic verification gates."""
    found: list[dict[str, Any]] = []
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
    """Hash analysis inputs: file inventory plus manifest/config contents.

    Arbitrary source contents do not affect the detected profile; hashing them
    made every development edit look like a stale profile.
    """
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
            hasher.update(b"path\0" + rel.encode("utf-8") + b"\0")
            if not _digest_content(rel, name):
                continue
            try:
                stat = path.stat()
                hasher.update(str(stat.st_size).encode() + b"\0")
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
    hasher.update(b"git\0" + (b"1" if (root / ".git").exists() else b"0"))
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


def _configured_gates_from_config(cfg: Any) -> list[dict[str, Any]]:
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
        stage = gate.get("stage")
        if isinstance(stage, str) and stage.strip():
            item["stage"] = stage.strip()
        cwd = gate.get("cwd")
        if isinstance(cwd, str) and cwd.strip():
            item["cwd"] = cwd.strip()
        produces = gate.get("produces")
        if (isinstance(produces, list)
                and all(isinstance(value, str) and value.strip() for value in produces)):
            item["produces"] = [value.strip() for value in produces]
        result.append(item)
    return result


def configured_gates(root: Path) -> list[dict[str, Any]]:
    """Read gates actually configured in .harness/config.json.

    Malformed entries are skipped: analyze stays read-only and tolerant, and
    `check` remains the place that validates config strictly.
    """
    return _configured_gates_from_config(_load_json(root, ".harness/config.json"))


def normalize_gates(gates: Any) -> list[tuple[str, tuple[str, ...], int | None, str, str, tuple[str, ...]]]:
    """Comparable gate tuples so doctor/analyze can detect drift between copies."""
    result: list[tuple[str, tuple[str, ...], int | None, str, str, tuple[str, ...]]] = []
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
        stage = gate.get("stage")
        stage = stage.strip() if isinstance(stage, str) and stage.strip() else "generic"
        cwd = gate.get("cwd")
        cwd = cwd.strip() if isinstance(cwd, str) and cwd.strip() else "."
        raw_produces = gate.get("produces")
        produces = (tuple(str(value) for value in raw_produces)
                    if isinstance(raw_produces, list) else ())
        result.append((name, tuple(str(part) for part in argv), timeout, stage, cwd, produces))
    return result


def build_analysis(root: Path, *, config_override: Any = None) -> dict[str, Any]:
    """Return the profile and generated project.md without writing."""
    root = Path(root)
    pkg = _load_json(root, "package.json")
    node = _detect_node(root, pkg)
    java = _detect_java(root)
    python = _detect_python(root)
    other = _simple_other_stacks(root)
    stacks: list[dict[str, Any]] = []
    if node:
        stacks.extend(node["stacks"])
    if java:
        stacks.append(java["stack"])
    if python:
        stacks.append(python["stack"])
    stacks.extend(other)

    runtime: dict[str, Any] = {}
    commands: dict[str, Any] = {}
    candidate_gates: list[dict[str, Any]] = []
    excluded_scripts: list[str] = []
    notes: list[str] = []
    ecosystems: list[str] = []
    for part in (node, java, python):
        if not part:
            continue
        ecosystems.append(part["ecosystem"])
        runtime.update({key: value for key, value in part["runtime"].items() if value is not None})
        _merge_commands(commands, part["commands"], part["ecosystem"])
        candidate_gates.extend(part["gates"])
        notes.extend(part["notes"])
        excluded_scripts.extend(part.get("excluded_scripts") or [])
    for stack in other:
        ecosystems.append(stack["id"])
    candidate_gates.sort(key=lambda gate: STAGE_ORDER.get(gate.get("stage", "generic"), len(STAGE_ORDER)))

    node_kind = node.get("node_kind") if node else None
    has_non_node_backend = bool(java or python or other)
    if node_kind == "fullstack" or (node_kind == "frontend" and has_non_node_backend):
        project_type = "fullstack"
    elif node_kind == "frontend":
        project_type = "frontend"
    elif has_non_node_backend or node_kind in ("backend", "node"):
        project_type = "backend"
    else:
        project_type = "unknown"

    raw_config = config_override if config_override is not None else _load_json(
        root, ".harness/config.json")
    policy = raw_config.get("gates_policy") if isinstance(raw_config, dict) else None
    allow_empty = isinstance(policy, dict) and policy.get("allow_empty") is True

    configured = _configured_gates_from_config(raw_config)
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
        if allow_empty:
            gaps.append({"id": "G-001", "kind": "gates-empty-allowed", "severity": "info",
                         "detail": "未发现可用门禁，但 config.gates_policy.allow_empty 已显式允许为空。"})
        else:
            gaps.append({"id": "G-001", "kind": "no-gates", "severity": "warning",
                         "detail": "未发现可用的候选质量门禁（build 不参与自动验证）；check/loop/finish 无法通过。"})
    if project_type == "frontend":
        gaps.append({"id": "G-002", "kind": "frontend-tests-skipped", "severity": "info",
                     "detail": "前端项目暂不自动生成单测/E2E 门禁，目前只做静态检查；如需可手工配置 gate。"})
    elif not (has_test_gate(configured) or has_test_gate(candidate_gates)):
        gaps.append({"id": "G-002", "kind": "missing-test", "severity": "warning",
                     "detail": "未发现 test 脚本或可确认的测试命令；不要宣称已有自动化测试。"})
    if not (root / ".git").exists():
        gaps.append({"id": "G-003", "kind": "no-git", "severity": "info",
                     "detail": "当前目录没有 .git；无法使用 git diff/commit 作为完整证据链。"})
    if gates:
        gaps.append({"id": "G-004", "kind": "gates-unverified", "severity": "info",
                     "detail": "gates 仅从配置解析，尚未在本机实际运行验证；以 check 的 runs 证据为准。"})
    build_skipped = [gate["name"] for gate in configured if (gate.get("stage") or "generic") == "build"]
    if build_skipped:
        gaps.append({"id": "G-005", "kind": "build-gate-skipped", "severity": "info",
                     "detail": "config 中的 build 门禁不会在内置工作流中运行：" + ", ".join(build_skipped)})
    for index, gap in enumerate(gaps, 1):
        gap["id"] = f"G-{index:03d}"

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
                    "vite.config.js", "uno.config.ts", "tailwind.config.ts", ".husky",
                    "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml",
                    "ruff.toml", "mypy.ini", "pytest.ini", "setup.cfg", "requirements.txt")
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
        "project_type": project_type,
        "ecosystems": ecosystems,
        "runtime": runtime,
        "stacks": stacks,
        "languages": _languages(root),
        "commands": commands,
        "gates": gates,
        "gates_source": gates_source,
        "candidate_gates": candidate_gates,
        "verification_notes": list(dict.fromkeys(notes)),
        "gaps": gaps,
        "risks": risks,
        "detected_configs": configs,
        "facts": [],
    }
    profile["facts"] = _facts(profile)

    # Human-readable one-page entry.  It deliberately has no generated topic tree.
    project = profile["project"]

    def gate_line(gate: dict[str, Any], source: str) -> str:
        stage = gate.get("stage") or "generic"
        cwd = gate.get("cwd") or "."
        extra = f"，cwd={cwd}" if cwd != "." else ""
        return f"- `{gate['name']}` [{stage}]: `{' '.join(gate['argv'])}`（{source}{extra}）"

    tech = " · ".join(f"{s['name']} {s.get('declared') or ''}".strip() for s in stacks[:12]) or "（未识别）"
    runtime_line = ", ".join(f"{k}={v}" for k, v in runtime.items() if v) or "（未发现）"
    gates_show = "\n".join(
        gate_line(g, "config.json") for g in configured
    ) or "\n".join(
        gate_line(g, "candidate") for g in candidate_gates
    ) or "- 未配置 gate"
    note_lines = "\n".join(f"- {note}" for note in profile["verification_notes"]) or "- 无额外说明"
    gap_lines = "\n".join(f"- [{g['id']}] {g['detail']}" for g in gaps) or "- 暂无"
    project_md = f"""# 项目上下文（starlink-harness 自动摘要）

> 本文件是可人工维护的一页入口；机器事实在 `profile.json`。
> 自动快照 `input_digest`：`{profile['input_digest']}`。
> 命令是否通过仍须看 `check/runs` 的真实证据，不要只看本页。

## 项目

- **名称**：{project['name']} {project.get('version') or ''}
- **类型**：{', '.join(project.get('kind') or [])}；识别为 {project_type}（{', '.join(ecosystems) or '未识别生态'}）
- **技术栈**：{tech}
- **运行时**：{runtime_line}
- **Git**：{'有' if project['git'] else '无'}

## 常用命令 / 质量门禁

{gates_show}

## 验证说明

- `build` 不参与自动验证（所有内置工作流均不运行）。
{note_lines}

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


def analyze_files(root: Path, *, refresh: bool = True, config_override: Any = None) -> dict[str, bytes]:
    """Return the two generated facts files: profile.json and project.md.

    ``profile.json`` is regenerable machine data.  ``project.md`` is refreshed
    only when missing, still the old 0.3.x template, or structurally an
    auto-generated page (its human appendix below PROJECT_MANUAL_HEADING is
    preserved).  No analysis topic documents are generated.
    """
    data = build_analysis(root, config_override=config_override)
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
    policy = cfg.get("gates_policy") if isinstance(cfg, dict) else None
    allow_empty = isinstance(policy, dict) and policy.get("allow_empty") is True
    if cfg and not cfg.get("gates") and not allow_empty:
        profile = build_analysis(root)["profile"]
        proposed = profile.get("candidate_gates") or profile.get("gates", [])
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
