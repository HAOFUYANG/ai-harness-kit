"""Tests for log redaction, log CLI and sharing-safety checks."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from harnesskit.cli import main
from harnesskit.install import doctor, install
from harnesskit.logs import audit_logs, sanitize_logs, show_logs, summarize_logs
from harnesskit.redact import redact_text
from harnesskit.storage import atomic, encoded, read_json
from harnesskit.tasks import check, load_task, loop, new_task, task_path


class RedactionTest(unittest.TestCase):
    def test_common_secrets_are_redacted_and_idempotent(self):
        text = "\n".join([
            "password=hunter2",
            "API_KEY=abc1234567890",
            'Authorization: Bearer abcdefghijklmnopqrstuv',
            "https://alice:s3cr3t@example.com/path",
            "OPENAI_API_KEY=sk-abcdefghijklmnopqrstuvwxyz123456",
            "GITHUB_TOKEN=ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "AKIAIOSFODNN7EXAMPLE",
            "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----",
            "token: string; password: [REDACTED:SECRET]",
        ])
        cleaned, count = redact_text(text)
        for secret in ("hunter2", "abc1234567890", "abcdefghijklmnopqrstuv",
                       "s3cr3t", "sk-abcdefghijklmnopqrstuvwxyz123456"):
            self.assertNotIn(secret, cleaned)
        self.assertIn("token: string", cleaned)
        self.assertGreaterEqual(count, 7)
        again, count2 = redact_text(cleaned)
        self.assertEqual(again, cleaned)
        self.assertEqual(count2, 0)


class LogFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        install(self.root, ["opencode"])
        cfg = read_json(self.root, ".harness/config.json")
        # This gate prints a secret-like value and receives one in argv (bad practice,
        # but exactly what a redactor must catch).
        cfg["gates"] = [{"name": "noisy", "argv": [
            sys.executable, "-c", "print('password=hunter2 token: abcdefghij')",
            "--token=verysecretgatevalue"], "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        new_task(self.root, "starlink-task-quick", "log test", "log-task", acceptance=["ok"])

    def test_gate_log_and_argv_are_redacted_and_counted(self):
        report = check(self.root, "log-task")
        self.assertTrue(report["passed"])
        run_id = report["id"]
        self.assertTrue(report["gates"][0]["log"].endswith("gate-0.txt"))
        self.assertEqual(list((self.root / task_path("log-task", f"runs/{run_id}")).glob("*.log")), [])
        log = (self.root / task_path("log-task", f"runs/{run_id}/gate-0.txt")).read_text(encoding="utf-8")
        self.assertNotIn("hunter2", log)
        self.assertNotIn("abcdefghijklmnop", log)
        self.assertIn("[REDACTED", log)
        self.assertGreaterEqual(report["redactions"], 2)
        self.assertEqual(report["gates"][0]["redactions"], 2)
        check_json = read_json(self.root, task_path("log-task", f"runs/{run_id}/check.json"))
        self.assertNotIn("verysecretgatevalue", json.dumps(check_json))
        self.assertIn("[REDACTED", json.dumps(check_json))

        # New logs are clean; audit finds nothing to do.
        audit = audit_logs(self.root)
        self.assertEqual(audit["total"], 0)

        # Simulate a pre-rename project: upgrade must migrate both the file
        # and the log paths persisted in check.json and task.json.
        run_dir = self.root / task_path("log-task", f"runs/{run_id}")
        (run_dir / "gate-0.txt").rename(run_dir / "gate-0.log")
        for relative in (task_path("log-task", f"runs/{run_id}/check.json"),
                         task_path("log-task", "task.json")):
            path = self.root / relative
            path.write_text(path.read_text(encoding="utf-8").replace("gate-0.txt", "gate-0.log"),
                            encoding="utf-8")
        upgraded = install(self.root, ["opencode"], upgrade=True)
        self.assertEqual(upgraded["log_extension_migration"]["renamed"], 1)
        self.assertFalse((run_dir / "gate-0.log").exists())
        self.assertTrue((run_dir / "gate-0.txt").exists())
        migrated_check = read_json(self.root, task_path("log-task", f"runs/{run_id}/check.json"))
        self.assertTrue(migrated_check["gates"][0]["log"].endswith("gate-0.txt"))
        migrated_task = load_task(self.root, "log-task")
        self.assertTrue(migrated_task["last_check"]["gates"][0]["log"].endswith("gate-0.txt"))

    def test_loop_prompt_uses_redacted_gate_output(self):
        cfg = read_json(self.root, ".harness/config.json")
        cfg["gates"] = [{"name": "failing", "argv": [
            sys.executable, "-c", "raise SystemExit('password=hunter2  specific failure')"],
            "timeout_seconds": 30}]
        atomic(self.root, ".harness/config.json", encoded(cfg))
        result = loop(self.root, "log-task", [sys.executable, "-c", "pass"], rounds=2)
        self.assertEqual(result["reason"], "max_rounds")
        run_id = result["rounds"][-1]["run"]
        prompt = self.root / task_path("log-task", f"runs/{run_id}/prompt.md")
        text = prompt.read_text(encoding="utf-8")
        self.assertNotIn("hunter2", text)
        self.assertIn("[REDACTED", text)
        self.assertIn("specific failure", text)

    def test_logs_cli_summary_show_audit_sanitize(self):
        report = check(self.root, "log-task")
        run_id = report["id"]

        def run_cli(*args):
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--project", str(self.root), *args])
            self.assertEqual(code, 0)
            return json.loads(out.getvalue())

        summary = run_cli("logs", "summary")
        self.assertEqual(summary["tasks"][0]["id"], "log-task")
        self.assertTrue(summary["audit"]["total"] == 0)
        shown = run_cli("logs", "show", "log-task", "--run", run_id)
        self.assertEqual(shown["run_id"], run_id)
        self.assertTrue(any(f["path"].endswith("gate-0.txt") for f in shown["files"]))

        # Simulate a legacy log containing an unexpected secret.
        legacy = self.root / task_path("log-task", f"runs/{run_id}/legacy.txt")
        legacy.write_text("token=legacytoken12345", encoding="utf-8")
        audit = run_cli("logs", "audit")
        self.assertGreater(audit["total"], 0)
        dry = run_cli("logs", "sanitize", "--dry-run")
        self.assertTrue(dry["changed"])
        self.assertIn("legacytoken12345", legacy.read_text(encoding="utf-8"))
        done = run_cli("logs", "sanitize")
        self.assertTrue(done["changed"])
        self.assertNotIn("legacytoken12345", legacy.read_text(encoding="utf-8"))
        self.assertEqual(audit_logs(self.root)["total"], 0)

    def test_doctor_warns_about_unredacted_legacy_log(self):
        run_id = check(self.root, "log-task")["id"]
        (self.root / task_path("log-task", f"runs/{run_id}/legacy.txt")).write_text(
            "api_key=supersecret123", encoding="utf-8")
        report = doctor(self.root)
        self.assertGreater(report["logs"]["suspicious"], 0)
        self.assertTrue(any("logs sanitize" in w for w in report["warnings"]))
        sanitized = sanitize_logs(self.root)
        self.assertIsNone(sanitized["backup_id"])  # no raw-secret backup is kept
        self.assertTrue(sanitized["irreversible"])
        self.assertEqual(audit_logs(self.root)["total"], 0)

    def test_upgrade_auto_sanitizes_legacy_logs_without_raw_backup(self):
        run_id = check(self.root, "log-task")["id"]
        legacy = self.root / task_path("log-task", f"runs/{run_id}/legacy.txt")
        legacy.write_text("password=upgradelegacysecret", encoding="utf-8")
        result = install(self.root, None, upgrade=True)
        self.assertIn("log-task", json.dumps(result.get("sanitized_logs", [])))
        self.assertNotIn("upgradelegacysecret", legacy.read_text(encoding="utf-8"))
        self.assertEqual(audit_logs(self.root)["total"], 0)
        for backup in (self.root / ".harness/backups").glob("*.json"):
            self.assertNotIn("upgradelegacysecret", backup.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
