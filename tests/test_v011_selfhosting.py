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
        # exactly the case where analysis.py reports no-gates + missing-test.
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


if __name__ == "__main__":
    unittest.main()
