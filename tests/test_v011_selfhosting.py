"""Self-hosting regression: doctor warnings must respect configured gates."""
from pathlib import Path
import tempfile
import unittest

from harnesskit.install import doctor, install
from harnesskit.storage import read_json


class SelfHostingDoctorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        # A Python-only repo has no package.json candidate gates, which is
        # exactly the case where analyze reports no-gates + missing-test.
        install(self.root, ["opencode"])

    def _write_gates(self, gates):
        path = self.root / ".harness/config.json"
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = gates
        path.write_text(__import__("json").dumps(cfg, ensure_ascii=False), encoding="utf-8")

    def test_doctor_filters_analysis_gap_warnings_when_gates_are_configured(self):
        warnings = doctor(self.root)["warnings"]
        self.assertTrue(any("未发现可用的候选质量门禁" in item for item in warnings))
        self.assertTrue(any("未发现 test 脚本" in item for item in warnings))

        self._write_gates([{"name": "unit-tests", "argv": ["python3.11", "-m", "unittest"],
                            "timeout_seconds": 30}])
        after = doctor(self.root)["warnings"]
        self.assertFalse(any("未发现可用的候选质量门禁" in item for item in after))
        self.assertFalse(any("未发现 test 脚本" in item for item in after))

        # A gate is configured, so no-gates is resolved; a build-only gate
        # does not justify pretending that a test gate exists.
        self._write_gates([{"name": "build", "argv": ["python3.11", "-m", "compileall"],
                            "timeout_seconds": 30}])
        non_test = doctor(self.root)["warnings"]
        self.assertFalse(any("未发现可用的候选质量门禁" in item for item in non_test))
        self.assertTrue(any("未发现 test 脚本" in item for item in non_test))

        self._write_gates([])
        empty = doctor(self.root)["warnings"]
        self.assertTrue(any("尚未配置质量门禁" in item for item in empty))
        self.assertTrue(any("未发现可用的候选质量门禁" in item for item in empty))

    def test_analyze_profile_reflects_configured_gates(self):
        from harnesskit.analysis import run_analyze

        self._write_gates([{"name": "unit-tests", "argv": ["python3.11", "-m", "unittest"],
                            "timeout_seconds": 30}])
        self.assertTrue(doctor(self.root)["profile"]["gates_stale"])

        run_analyze(self.root)
        profile = read_json(self.root, ".harness/profile.json")
        self.assertEqual(profile["gates_source"], "configured")
        self.assertEqual(profile["gates"], [{"name": "unit-tests",
                                             "argv": ["python3.11", "-m", "unittest"],
                                             "timeout_seconds": 30}])
        kinds = {gap["kind"] for gap in profile["gaps"]}
        self.assertNotIn("no-gates", kinds)
        self.assertNotIn("missing-test", kinds)
        self.assertIn("gates-unverified", kinds)
        project_md = (self.root / ".harness/project.md").read_text(encoding="utf-8")
        self.assertIn("unit-tests", project_md)
        self.assertIn("config.json", project_md)

        after = doctor(self.root)
        self.assertFalse(after["profile"]["gates_stale"])
        self.assertFalse(any("未发现可用的候选质量门禁" in item for item in after["warnings"]))
        self.assertFalse(any("未发现 test 脚本" in item for item in after["warnings"]))
        self.assertFalse(any("profile.json 记录的门禁" in item for item in after["warnings"]))

        self._write_gates([{"name": "build", "argv": ["python3.11", "-m", "compileall"],
                            "timeout_seconds": 30}])
        stale = doctor(self.root)
        self.assertTrue(stale["profile"]["gates_stale"])
        self.assertTrue(any("profile.json 记录的门禁" in item for item in stale["warnings"]))


if __name__ == "__main__":
    unittest.main()
