"""Multi-ecosystem verification discovery, gate selection and migration."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from harnesskit.analysis import (
    _java_runner, _py_tool_argv, _pyproject_dependencies, _python_runner,
    build_analysis,
)
from harnesskit.cli import main
from harnesskit.definitions import workflow_record
from harnesskit.install import doctor, install
from harnesskit.storage import HarnessError, atomic, encoded, read_json
from harnesskit.tasks import (
    approve_plan, check, config, finish, load_task, new_task, record_evidence, task_context,
    task_path,
)

QUICK = "starlink-task-quick"
COMPLEX = "starlink-task-complex"


class VerificationBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_package(self, scripts=None, dependencies=None, dev_dependencies=None,
                      package_manager=None):
        payload = {
            "name": "fixture-app",
            "version": "1.0.0",
            "scripts": scripts or {},
            "dependencies": dependencies or {},
            "devDependencies": dev_dependencies or {},
        }
        if package_manager:
            payload["packageManager"] = package_manager
        self.write("package.json", json.dumps(payload))

    def write_config(self, gates, allow_empty=False):
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = gates
        if allow_empty:
            cfg["gates_policy"] = {"allow_empty": True}
        atomic(self.root, ".harness/config.json", encoded(cfg))

    def install(self):
        return install(self.root, ["opencode"])

    def gate(self, name, argv, stage="generic", **extra):
        return {"name": name, "argv": argv, "timeout_seconds": 30, "stage": stage, **extra}


class FrontendAndNodeTest(VerificationBase):
    def test_frontend_discovers_static_gates_only(self):
        self.write_package(
            scripts={
                "type-check": "vue-tsc --noEmit",
                "lint:check": "eslint .",
                "style:check": "stylelint 'src/**/*.css'",
                "format:check": "prettier --check .",
                "test": "vitest run",
                "test:e2e": "playwright test",
                "build": "vite build",
            },
            dev_dependencies={
                "vue": "^3.5.0", "vite": "^8.0.0", "typescript": "^5.6.0",
                "vitest": "^2.0.0", "playwright": "^1.48.0",
            },
            package_manager="pnpm@10.0.0",
        )
        self.install()
        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["project_type"], "frontend")
        self.assertEqual(profile["ecosystems"], ["node"])
        self.assertEqual([g["name"] for g in profile["gates"]],
                         ["typecheck", "lint", "style", "format"])
        self.assertEqual([g["stage"] for g in profile["gates"]],
                         ["typecheck", "lint", "style", "format"])
        self.assertTrue(all(g["argv"][0] == "pnpm" for g in profile["gates"]))
        self.assertTrue(all(g["cwd"] == "." for g in profile["gates"]))
        self.assertNotIn("build", [g["name"] for g in profile["candidate_gates"]])
        self.assertNotIn("test", [g["name"] for g in profile["candidate_gates"]])
        notes = "\n".join(profile["verification_notes"])
        self.assertIn("前端项目暂不生成单测/E2E", notes)
        self.assertIn("build 不参与自动验证", notes)
        gap_kinds = {gap["kind"] for gap in profile["gaps"]}
        self.assertIn("frontend-tests-skipped", gap_kinds)
        self.assertNotIn("missing-test", gap_kinds)
        cfg = read_json(self.root, ".harness/config.json")
        self.assertEqual(cfg["gates"], profile["gates"])

    def test_node_backend_uses_real_scripts_without_build(self):
        self.write_package(
            scripts={
                "type-check": "tsc --noEmit",
                "lint": "eslint . --fix",
                "lint:check": "eslint .",
                "style": "stylelint --watch 'src/**/*.css'",
                "format:check": "prettier --check .",
                "test:unit": "vitest",
                "test:integration": "node integration.js",
                "test:e2e": "playwright test",
                "e2e-legacy": "node e2e.js",
                "build": "tsc -p tsconfig.build.json",
            },
            dependencies={"express": "^4.19.0"},
            dev_dependencies={"typescript": "^5.6.0", "vitest": "^2.0.0",
                              "playwright": "^1.48.0"},
            package_manager="npm@10.0.0",
        )
        self.install()
        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["project_type"], "backend")
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertEqual([g["name"] for g in profile["gates"]],
                         ["typecheck", "lint", "format", "test", "integration", "e2e"])
        self.assertNotIn("build", by_name)
        self.assertEqual(by_name["test"]["argv"], ["npm", "run", "test:unit", "--", "--run"])
        self.assertEqual(by_name["e2e"]["argv"], ["npm", "run", "test:e2e"])
        self.assertEqual(by_name["integration"]["argv"], ["npm", "run", "test:integration"])
        self.assertNotIn("style", by_name)
        self.assertTrue(any("--watch" in note for note in profile["verification_notes"]))
        self.assertTrue(any(risk["kind"] == "mutating-script" for risk in profile["risks"]))
        self.assertNotIn("missing-test", {gap["kind"] for gap in profile["gaps"]})

    def test_e2e_script_without_tool_is_not_a_gate(self):
        self.write_package(
            scripts={"test:e2e": "node e2e.js", "test": "vitest --watch"},
            dependencies={"express": "^4.19.0"},
            package_manager="npm@10.0.0",
        )
        profile = build_analysis(self.root)["profile"]
        self.assertEqual(profile["gates"], [])
        self.assertTrue(any("--watch" in note for note in profile["verification_notes"]))

    def test_fullstack_keeps_backend_tests_while_frontend_stays_static(self):
        self.write_package(
            scripts={"type-check": "vue-tsc --noEmit", "lint:check": "eslint .",
                     "test": "vitest run", "build": "vite build"},
            dev_dependencies={"vue": "^3.5.0", "vite": "^8.0.0", "vitest": "^2.0.0"},
            package_manager="npm@10.0.0",
        )
        self.write("pyproject.toml", '[project]\nname = "api"\ndependencies = [\n  "pytest>=8",\n]\n')
        self.write("src/api.py", "VALUE = 1\n")
        self.write("tests/test_api.py", "def test_value():\n    assert True\n")
        profile = build_analysis(self.root)["profile"]
        self.assertEqual(profile["project_type"], "fullstack")
        self.assertEqual(profile["ecosystems"], ["node", "python"])
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertIn("typecheck", by_name)
        self.assertIn("lint", by_name)
        self.assertNotIn("build", by_name)
        self.assertIn("test", by_name)
        self.assertIn("pytest", " ".join(by_name["test"]["argv"]))
        self.assertNotIn("vitest", " ".join(by_name["test"]["argv"]))
        self.assertNotIn("missing-test", {gap["kind"] for gap in profile["gaps"]})


class JavaAndPythonDiscoveryTest(VerificationBase):
    def test_maven_uses_wrapper_plugins_and_only_declared_tools(self):
        self.write("pom.xml", """<project>
  <build><plugins>
    <plugin><artifactId>maven-checkstyle-plugin</artifactId></plugin>
    <plugin><artifactId>spotless-maven-plugin</artifactId></plugin>
    <plugin><artifactId>maven-failsafe-plugin</artifactId></plugin>
  </plugins></build>
</project>""")
        wrapper = self.write("mvnw", "#!/bin/sh\nexit 0\n")
        wrapper.chmod(0o755)
        self.write("src/test/java/AppTest.java", "class AppTest {}\n")
        self.install()
        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["project_type"], "backend")
        self.assertIn("java", profile["ecosystems"])
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertEqual(set(by_name), {"compile", "checkstyle", "spotless", "test", "integration"})
        self.assertEqual(by_name["compile"]["argv"], ["./mvnw", "-B", "-q", "test-compile"])
        self.assertEqual(by_name["compile"]["stage"], "compile")
        self.assertEqual(by_name["checkstyle"]["argv"], ["./mvnw", "-B", "-q", "checkstyle:check"])
        self.assertEqual(by_name["spotless"]["argv"], ["./mvnw", "-B", "-q", "spotless:check"])
        self.assertEqual(by_name["test"]["argv"], ["./mvnw", "-B", "-q", "test"])
        self.assertEqual(by_name["integration"]["argv"], ["./mvnw", "-B", "-q", "verify"])
        self.assertNotIn("build", by_name)
        self.assertNotIn("missing-test", {gap["kind"] for gap in profile["gaps"]})

    def test_maven_without_tests_or_wrapper_reports_gaps(self):
        from unittest.mock import patch
        self.write("pom.xml", "<project></project>\n")
        with patch("harnesskit.analysis.shutil.which", return_value=None):
            profile = build_analysis(self.root)["profile"]
        self.assertEqual(profile["candidate_gates"], [])
        notes = "\n".join(profile["verification_notes"])
        self.assertIn("未生成 Java 门禁", notes)
        self.assertIn("missing-test", {gap["kind"] for gap in profile["gaps"]})
        runner = _java_runner(self.root, "maven", platform="posix", which=lambda name: None)
        self.assertEqual(runner, (None, None))

    def test_gradle_detects_declared_plugins_and_integration_task(self):
        self.write("build.gradle", """plugins {
  id 'com.diffplug.spotless' version '6.25.0'
  id 'checkstyle'
}
tasks.register('integrationTest')
""")
        wrapper = self.write("gradlew", "#!/bin/sh\nexit 0\n")
        wrapper.chmod(0o755)
        self.write("src/test/kotlin/AppTest.kt", "class AppTest\n")
        profile = build_analysis(self.root)["profile"]
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertEqual(set(by_name), {"compile", "checkstyle", "spotless", "test", "integration"})
        self.assertEqual(by_name["compile"]["argv"], ["./gradlew", "--console=plain", "testClasses"])
        self.assertEqual(by_name["test"]["argv"], ["./gradlew", "--console=plain", "test"])
        self.assertEqual(by_name["integration"]["argv"],
                         ["./gradlew", "--console=plain", "integrationTest"])
        self.assertEqual(by_name["spotless"]["argv"], ["./gradlew", "--console=plain", "spotlessCheck"])
        self.assertEqual(by_name["checkstyle"]["argv"],
                         ["./gradlew", "--console=plain", "checkstyleMain"])

    def test_python_uv_ruff_mypy_pytest(self):
        self.write("pyproject.toml", """[project]
name = "demo"
requires-python = ">=3.10"
dependencies = [
  "pytest>=8",
  "ruff>=0.5",
  "mypy>=1.8",
]

[tool.uv]
package = true

[tool.ruff]
line-length = 100

[tool.ruff.format]
quote-style = "double"

[tool.mypy]
python_version = "3.11"

[tool.pytest.ini_options]
addopts = "-q"
""")
        self.write("uv.lock", "")
        self.write("src/demo.py", "VALUE = 1\n")
        self.write("tests/test_demo.py", "def test_demo():\n    assert True\n")
        profile = build_analysis(self.root)["profile"]
        self.assertEqual(profile["project_type"], "backend")
        self.assertIn("python", profile["ecosystems"])
        self.assertEqual(profile["runtime"]["python_runner"], "uv")
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertEqual(set(by_name), {"compile", "typecheck", "lint", "format", "test"})
        self.assertEqual(by_name["compile"]["argv"],
                         ["uv", "run", "python", "-m", "compileall", "-q", "src"])
        self.assertEqual(by_name["lint"]["argv"], ["uv", "run", "ruff", "check", "."])
        self.assertEqual(by_name["format"]["argv"],
                         ["uv", "run", "ruff", "format", "--check", "."])
        self.assertEqual(by_name["typecheck"]["argv"], ["uv", "run", "mypy", "."])
        self.assertEqual(by_name["test"]["argv"], ["uv", "run", "pytest", "-q"])
        self.assertNotIn("build", by_name)

    def test_python_poetry_pyright_and_unittest_fallback(self):
        self.write("pyproject.toml", """[project]
name = "demo"

[tool.poetry]
name = "demo"

[tool.pyright]
include = ["src"]
""")
        self.write("poetry.lock", "")
        self.write("tests/test_one.py", "import unittest\n")
        profile = build_analysis(self.root)["profile"]
        self.assertEqual(profile["runtime"]["python_runner"], "poetry")
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertEqual(by_name["typecheck"]["argv"], ["poetry", "run", "pyright"])
        self.assertEqual(by_name["test"]["argv"],
                         ["poetry", "run", "python", "-m", "unittest", "discover", "-s", "tests", "-q"])
        self.assertNotIn("lint", by_name)
        self.assertNotIn("format", by_name)
        self.assertTrue(any("unittest discover" in note for note in profile["verification_notes"]))

    def test_python_requirements_runner_prefers_venv_python(self):
        self.write("requirements.txt", "pytest==8.0.0\n")
        venv_python = self.write(".venv/bin/python", "")
        self.assertTrue(venv_python.is_file())
        self.write("tests/test_two.py", "def test_two():\n    assert True\n")
        profile = build_analysis(self.root)["profile"]
        self.assertEqual(profile["runtime"]["python_runner"], ".venv/bin/python")
        by_name = {g["name"]: g for g in profile["gates"]}
        self.assertEqual(by_name["test"]["argv"], [".venv/bin/python", "-m", "pytest", "-q"])
        self.assertEqual(by_name["compile"]["argv"],
                         [".venv/bin/python", "-m", "compileall", "-q", "."])

    def test_python_targets_prefer_src_directory(self):
        self.write("pyproject.toml", "[project]\nname = 'demo'\n")
        self.write("src/pkg/__init__.py", "")
        profile = build_analysis(self.root)["profile"]
        compile_gate = next(g for g in profile["gates"] if g["name"] == "compile")
        self.assertEqual(compile_gate["argv"][-1], "src")

    def test_platform_specific_runners(self):
        self.write("pom.xml", "<project/>")
        self.write("mvnw.cmd", "@echo off\n")
        self.write("gradlew.bat", "@echo off\n")
        self.assertEqual(_java_runner(self.root, "maven", platform="nt", which=lambda name: None),
                         (["mvnw.cmd"], "wrapper"))
        self.assertEqual(_java_runner(self.root, "gradle", platform="nt", which=lambda name: None),
                         (["gradlew.bat"], "wrapper"))
        self.write(".venv/Scripts/python.exe", "")
        runner = _python_runner(self.root, "", platform="nt")
        self.assertEqual(runner["label"], ".venv/Scripts/python.exe")
        self.assertEqual(_py_tool_argv(runner, "ruff", "check", "."),
                         [".venv/Scripts/python.exe", "-m", "ruff", "check", "."])

    def test_pyproject_dependency_parser_ignores_description(self):
        text = """[project]
name = "demo"
description = "A pytest helper that mentions ruff"
dependencies = [
  "requests>=2",
]

[project.optional-dependencies]
dev = ["pytest>=8", "mypy==1.8"]
"""
        deps = _pyproject_dependencies(text)
        self.assertIn("requests", deps)
        self.assertIn("pytest", deps)
        self.assertIn("mypy", deps)
        self.assertNotIn("ruff", deps)
        self.assertNotIn("a", deps)


class GateSelectionAndExecutionTest(VerificationBase):
    def test_quick_and_complex_run_same_gates_and_skip_build(self):
        self.install()
        marker = self.root / "built.marker"
        self.write_config([
            self.gate("test-gate", [sys.executable, "-c", "print('test')"], "test"),
            self.gate("build-gate", [sys.executable, "-c",
                                     "from pathlib import Path; Path('built.marker').write_text('x')"],
                      "build"),
            self.gate("compile-gate", [sys.executable, "-c", "print('compile')"], "compile"),
            self.gate("generic-gate", [sys.executable, "-c", "print('generic')"]),
            self.gate("lint-gate", [sys.executable, "-c", "print('lint')"], "lint"),
        ])
        quick = new_task(self.root, QUICK, "快速任务", "quick-task", ["验收通过"])
        complex_task = new_task(self.root, COMPLEX, "复杂任务", "complex-task", ["验收通过"])
        expected = ["compile-gate", "lint-gate", "test-gate", "generic-gate"]
        for task_id in ("quick-task", "complex-task"):
            plan = task_context(self.root, task_id)["verification"]
            self.assertEqual([g["name"] for g in plan["gates"]], expected)
            self.assertEqual(plan["skipped_gates"],
                             [{"name": "build-gate", "stage": "build", "reason": "build_not_run"}])
            self.assertTrue(plan["runnable"])
            self.assertTrue(all(g["available"] for g in plan["gates"]))
            self.assertTrue(any("build 不参与自动验证" in note for note in plan["notes"]))
        report = check(self.root, quick["id"])
        self.assertTrue(report["passed"])
        self.assertEqual([g["name"] for g in report["gates"]], expected)
        self.assertEqual([g["stage"] for g in report["gates"]], ["compile", "lint", "test", "generic"])
        self.assertEqual(report["skipped_gates"][0]["name"], "build-gate")
        self.assertEqual(report["workflow"], QUICK)
        self.assertFalse(marker.exists())
        finish(self.root, quick["id"], "完成", confirmed_by="自动测试")
        delivery = (self.root / task_path(quick["id"], "delivery.md")).read_text(encoding="utf-8")
        self.assertIn("已运行：compile-gate(compile)", delivery)
        self.assertIn("已跳过：build-gate（build_not_run）", delivery)
        self.assertIn("build 不在内置工作流中运行", delivery)

        (self.root / task_path(complex_task["id"], "plan.md")).write_text(
            "# 计划\n\n- 使用与 quick 相同的非 build gate 验证\n", encoding="utf-8")
        approve_plan(self.root, complex_task["id"], "测试用户")
        report = check(self.root, complex_task["id"])
        self.assertTrue(report["passed"])
        self.assertEqual([g["name"] for g in report["gates"]], expected)
        self.assertEqual(report["workflow"], COMPLEX)
        self.assertFalse(marker.exists())
        for key in ("requirements", "architecture", "risks", "verification"):
            record_evidence(self.root, complex_task["id"], key, f"{key} ok", "plan.md")
        finish(self.root, complex_task["id"], "复杂任务完成", confirmed_by="自动测试")

    def test_only_build_gate_is_an_error_unless_allow_empty(self):
        self.install()
        marker = self.root / "built.marker"
        self.write_config([self.gate(
            "build-gate",
            [sys.executable, "-c", "from pathlib import Path; Path('built.marker').write_text('x')"],
            "build")])
        new_task(self.root, QUICK, "构建跳过", "skip-build", ["ok"])
        with self.assertRaises(HarnessError) as ctx:
            check(self.root, "skip-build")
        self.assertIn("没有可运行的质量门禁", str(ctx.exception))
        self.assertIn("build", str(ctx.exception))
        with self.assertRaises(HarnessError) as ctx:
            from harnesskit.tasks import loop
            loop(self.root, "skip-build", [sys.executable, "-c", "pass"])
        self.assertIn("没有可运行的质量门禁", str(ctx.exception))
        self.assertFalse(marker.exists())

        self.write_config([self.gate(
            "build-gate",
            [sys.executable, "-c", "from pathlib import Path; Path('built.marker').write_text('x')"],
            "build")], allow_empty=True)
        report = check(self.root, "skip-build")
        self.assertTrue(report["passed"])
        self.assertTrue(report["no_gates_acknowledged"])
        self.assertEqual(report["gates"], [])
        self.assertEqual(report["skipped_gates"][0]["reason"], "build_not_run")
        self.assertFalse(marker.exists())

    def test_allow_empty_requires_explicit_opt_in(self):
        self.install()
        self.write_config([])
        new_task(self.root, QUICK, "空门禁", "empty", ["ok"])
        with self.assertRaises(HarnessError) as ctx:
            check(self.root, "empty")
        self.assertIn("没有质量门禁", str(ctx.exception))

        self.write_config([], allow_empty=True)
        from harnesskit.analysis import run_analyze
        run_analyze(self.root)
        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["gates"], [])
        self.assertIn("gates-empty-allowed", {gap["kind"] for gap in profile["gaps"]})
        plan = task_context(self.root, "empty")["verification"]
        self.assertTrue(plan["runnable"])
        self.assertEqual(plan["gates"], [])
        report = check(self.root, "empty")
        self.assertTrue(report["passed"])
        self.assertTrue(report["no_gates_acknowledged"])
        finish(self.root, "empty", "无自动验证", confirmed_by="自动测试")
        delivery = (self.root / task_path("empty", "delivery.md")).read_text(encoding="utf-8")
        self.assertIn("配置显式允许空门禁", delivery)

    def test_legacy_gate_without_stage_runs_as_generic(self):
        self.install()
        self.write_config([{"name": "legacy", "argv": [sys.executable, "-c", "print('legacy')"],
                            "timeout_seconds": 30}])
        new_task(self.root, QUICK, "旧配置", "legacy", ["ok"])
        plan = task_context(self.root, "legacy")["verification"]
        self.assertEqual(plan["gates"][0]["stage"], "generic")
        self.assertEqual(plan["gates"][0]["cwd"], ".")
        report = check(self.root, "legacy")
        self.assertTrue(report["passed"])
        self.assertEqual(report["gates"][0]["stage"], "generic")

    def test_gate_cwd_env_produces_and_fingerprint(self):
        self.install()
        (self.root / "sub").mkdir()
        self.write_config([self.gate(
            "cwd-gate",
            [sys.executable, "-c",
             "from pathlib import Path; Path('nested.txt').write_text('ok')"],
            "lint", cwd="sub", produces=["sub/nested.txt"])])
        new_task(self.root, QUICK, "cwd", "cwd-task", ["ok"])
        report = check(self.root, "cwd-task")
        self.assertTrue(report["passed"], report)
        self.assertTrue((self.root / "sub/nested.txt").is_file())
        self.assertEqual(report["gates"][0]["cwd"], "sub")

        (self.root / "sub/nested.txt").unlink()
        self.write_config([self.gate(
            "cwd-gate",
            [sys.executable, "-c",
             "from pathlib import Path; Path('nested.txt').write_text('ok')"],
            "lint", cwd="sub")])
        report = check(self.root, "cwd-task")
        self.assertFalse(report["passed"])
        self.assertFalse(report["source_unchanged"])

        (self.root / "sub/nested.txt").unlink()
        self.write_config([self.gate(
            "env-gate",
            [sys.executable, "-c",
             "import json, os; from pathlib import Path; Path('sub/env.json').write_text("
             "json.dumps({k: os.environ.get(k) for k in ('CI', 'NO_COLOR', 'PYTHONDONTWRITEBYTECODE')}))"],
            "lint", produces=["sub/env.json"])])
        report = check(self.root, "cwd-task")
        self.assertTrue(report["passed"], report)
        env = json.loads((self.root / "sub/env.json").read_text(encoding="utf-8"))
        self.assertTrue(env["CI"])
        self.assertTrue(env["NO_COLOR"])
        self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")

    def test_gate_validation_cwd_and_unavailable_command(self):
        self.install()
        new_task(self.root, QUICK, "不可用", "unavailable", ["ok"])
        self.write_config([self.gate("missing-cmd", ["definitely-missing-cmd-v16"], "lint")])
        plan = task_context(self.root, "unavailable")["verification"]
        self.assertFalse(plan["gates"][0]["available"])
        self.assertTrue(any("命令不可用" in item for item in doctor(self.root)["warnings"]))
        report = check(self.root, "unavailable")
        self.assertFalse(report["passed"])
        self.assertTrue(report["gates"][0]["unavailable"])
        self.assertEqual(report["gates"][0]["exit_code"], 127)
        self.assertIn("definitely-missing-cmd-v16", report["gates"][0]["error"])

        self.write_config([self.gate("bad-cwd", [sys.executable, "-c", "pass"], "lint",
                                     cwd="does-not-exist")])
        report = check(self.root, "unavailable")
        self.assertFalse(report["passed"])
        self.assertTrue(report["gates"][0]["unavailable"])
        self.assertIn("does-not-exist", report["gates"][0]["error"])

        self.write_config([self.gate("escape", [sys.executable, "-c", "pass"], "lint",
                                     cwd="../outside")])
        with self.assertRaises(HarnessError) as ctx:
            config(self.root)
        self.assertIn("cwd", str(ctx.exception))

        self.write_config([self.gate("bad-stage", [sys.executable, "-c", "pass"], "nope")])
        with self.assertRaises(HarnessError) as ctx:
            config(self.root)
        self.assertIn("stage", str(ctx.exception))

        self.write_config([self.gate("bad-produces", [sys.executable, "-c", "pass"], "lint",
                                     produces=["../out"])])
        with self.assertRaises(HarnessError) as ctx:
            config(self.root)
        self.assertIn("produces", str(ctx.exception))

    def test_custom_workflow_check_stages_limits_gates(self):
        self.write(".harness/custom/workflows/lint-only.json", json.dumps({
            "title": "仅 Lint",
            "roles": ["developer"],
            "steps": ["只跑 lint"],
            "deliverables": ["通过"],
            "context_policy": {"check_stages": ["lint"]},
        }))
        self.install()
        self.write_config([
            self.gate("lint-gate", [sys.executable, "-c", "print('lint')"], "lint"),
            self.gate("test-gate", [sys.executable, "-c", "print('test')"], "test"),
            self.gate("build-gate", [sys.executable, "-c", "print('build')"], "build"),
        ])
        new_task(self.root, "lint-only", "自定义流程", "lint-only-task", ["ok"])
        plan = task_context(self.root, "lint-only-task")["verification"]
        self.assertEqual(plan["check_stages"], ["lint"])
        self.assertEqual([g["name"] for g in plan["gates"]], ["lint-gate"])
        self.assertEqual({item["name"]: item["reason"] for item in plan["skipped_gates"]},
                         {"test-gate": "stage_not_selected", "build-gate": "build_not_run"})
        report = check(self.root, "lint-only-task")
        self.assertTrue(report["passed"])
        self.assertEqual([g["name"] for g in report["gates"]], ["lint-gate"])
        new_task(self.root, QUICK, "默认流程", "quick-task", ["ok"])
        plan = task_context(self.root, "quick-task")["verification"]
        self.assertEqual([g["name"] for g in plan["gates"]], ["lint-gate", "test-gate"])

        base = {"title": "坏配置", "roles": ["developer"], "steps": ["x"],
                "deliverables": ["x"]}
        for stages in (["build"], ["unknown"], []):
            payload = {**base, "context_policy": {"check_stages": stages}}
            with self.assertRaises(HarnessError):
                workflow_record("bad-workflow", payload, origin="custom")

    def test_check_dry_run_does_not_execute_or_write(self):
        self.install()
        self.write_config([self.gate("ok-gate", [sys.executable, "-c", "print('ok')"], "lint")])
        new_task(self.root, QUICK, "dry run", "dry", ["ok"])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--project", str(self.root), "check", "dry", "--dry-run"])
        self.assertEqual(code, 0, err.getvalue())
        payload = json.loads(out.getvalue())
        self.assertEqual([g["name"] for g in payload["gates"]], ["ok-gate"])
        self.assertTrue(payload["runnable"])
        self.assertFalse((self.root / f".harness/tasks/{'dry'}/runs").exists())
        self.assertIsNone(load_task(self.root, "dry")["last_check"])

        self.write_config([])
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--project", str(self.root), "check", "dry", "--dry-run"])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out.getvalue())["runnable"])


class MigrationAndDoctorTest(VerificationBase):
    def _write_legacy_auto_state(self, extra_gate=None):
        self.write_package(
            scripts={"type-check": "tsc --noEmit", "lint:check": "eslint .",
                     "test": "jest --ci", "build": "tsc -p tsconfig.build.json"},
            dependencies={"express": "^4.19.0"},
            dev_dependencies={"typescript": "^5.6.0", "jest": "^29.0.0"},
            package_manager="npm@10.0.0",
        )
        self.install()
        old_gates = [
            {"name": "typecheck", "argv": ["npm", "run", "type-check"], "timeout_seconds": 180},
            {"name": "build", "argv": ["npm", "run", "build"], "timeout_seconds": 300},
        ]
        config_gates = list(old_gates)
        if extra_gate:
            config_gates.append(extra_gate)
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = config_gates
        atomic(self.root, ".harness/config.json", encoded(cfg))
        profile = read_json(self.root, ".harness/profile.json")
        profile["gates"] = old_gates
        profile["candidate_gates"] = old_gates
        profile["gates_source"] = "candidate"
        atomic(self.root, ".harness/profile.json", encoded(profile))

    def test_upgrade_migrates_unmodified_legacy_candidates(self):
        self._write_legacy_auto_state()
        result = install(self.root, None, upgrade=True)
        self.assertTrue(result["gates_refreshed"])
        cfg = read_json(self.root, ".harness/config.json")
        names = [g["name"] for g in cfg["gates"]]
        self.assertNotIn("build", names)
        self.assertIn("typecheck", names)
        self.assertIn("lint", names)
        self.assertIn("test", names)
        self.assertTrue(all(g.get("stage") for g in cfg["gates"]))
        self.assertTrue(all(g.get("cwd") == "." for g in cfg["gates"]))
        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["gates"], cfg["gates"])
        self.assertFalse(doctor(self.root)["profile"]["gates_stale"])
        again = install(self.root, None, upgrade=True)
        self.assertFalse(again["gates_refreshed"])

    def test_modified_legacy_config_is_preserved_until_explicit_refresh(self):
        custom = {"name": "custom", "argv": [sys.executable, "-c", "pass"],
                  "timeout_seconds": 30}
        self._write_legacy_auto_state(extra_gate=custom)
        result = install(self.root, None, upgrade=True)
        self.assertFalse(result["gates_refreshed"])
        cfg = read_json(self.root, ".harness/config.json")
        names = [g["name"] for g in cfg["gates"]]
        self.assertIn("custom", names)
        self.assertIn("build", names)
        report = doctor(self.root)
        self.assertTrue(any("检测到名为 build" in item for item in report["warnings"]))
        refreshed = install(self.root, None, upgrade=True, refresh_gates=True)
        self.assertTrue(refreshed["gates_refreshed"])
        cfg = read_json(self.root, ".harness/config.json")
        self.assertNotIn("build", [g["name"] for g in cfg["gates"]])
        self.assertNotIn("custom", [g["name"] for g in cfg["gates"]])

    def test_doctor_reports_stage_build_skipped_and_project_type(self):
        self.install()
        self.write_config([self.gate("compile", [sys.executable, "-c", "pass"], "compile"),
                           self.gate("build", [sys.executable, "-c", "pass"], "build")])
        report = doctor(self.root)
        self.assertEqual(report["verification"]["project_type"], "unknown")
        self.assertEqual([g["name"] for g in report["gate_plan"]["skipped_gates"]], ["build"])
        self.assertTrue(any("stage=build" in item for item in report["warnings"]))
        details = {item["name"]: item for item in report["gate_plan"]["gates"]}
        self.assertTrue(details["compile"]["runnable"])
        self.assertFalse(details["build"]["runnable"])


if __name__ == "__main__":
    unittest.main()
