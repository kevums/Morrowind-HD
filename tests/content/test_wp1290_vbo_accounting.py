"""Exercise the actual PowerShell gate against captured and corrupted evidence."""
import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts/run-vbo-internal-profile-rpcs3-wp1290.ps1"
CAPTURES = ROOT / "reports/runtime"


@unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
class VboAccountingTests(unittest.TestCase):
    def analyze(self, capture, mutate_result=None, mutate_tty=None):
        source = CAPTURES / f"wp1290-vbo-internal-profile-rpcs3-{capture:04d}"
        if not source.exists():
            self.skipTest("Local runtime evidence is required")
        with tempfile.TemporaryDirectory(prefix="wp1290-gate-") as directory:
            path = pathlib.Path(directory)
            result = json.loads((source / "result.json").read_text())
            if mutate_result:
                mutate_result(result)
            original = json.dumps(result).encode()
            (path / "result.json").write_bytes(original)
            tty = (source / "TTY.log").read_text()
            if mutate_tty:
                tty = mutate_tty(tty)
            (path / "TTY.log").write_text(tty)
            run = subprocess.run(
                [shutil.which("pwsh"), "-NoProfile", "-File", str(RUNNER),
                 "-Rpcs3Exe", str(path / "unused.exe"),
                 "-EvidenceDirectory", directory, "-AnalyzeExisting"],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual((path / "result.json").read_bytes(), original)
            analysis = path / "wp1290-analysis.json"
            return run.returncode, json.loads(analysis.read_text()) if analysis.exists() else None

    def test_accepted_repeat_reconciles(self):
        code, result = self.analyze(2)
        self.assertEqual(code, 0)
        self.assertTrue(result["passed"])
        self.assertEqual(result["vbo_internal_profile_totals"]["collectionUs"], 6483)

    def test_original_probe_outlier_remains_rejected(self):
        code, result = self.analyze(1)
        self.assertNotEqual(code, 0)
        self.assertFalse(result["vbo_internal_profile_accounting_passed"])
        self.assertTrue(result["vbo_internal_profile_corpus_passed"])
        self.assertTrue(result["vbo_internal_profile_runtime_passed"])

    def test_missing_sample_rejects(self):
        code, result = self.analyze(2, mutate_tty=lambda tty: tty.replace(
            "OPENMW_PS3_WP1290_VBO_INTERNAL_PROFILE schema=1", "REMOVED_SAMPLE", 1))
        self.assertNotEqual(code, 0)
        self.assertFalse(result["vbo_internal_profile_corpus_passed"])

    def test_phase_sum_corruption_rejects(self):
        code, result = self.analyze(2, mutate_tty=lambda tty: tty.replace(
            " collection_us=", " collection_us=999", 1))
        self.assertNotEqual(code, 0)
        self.assertFalse(result["vbo_internal_profile_accounting_passed"])

    def test_inherited_failure_is_not_reset(self):
        code, result = self.analyze(2, mutate_result=lambda r: r.update(
            inherited_wp1289_runner_exit_code=1))
        self.assertNotEqual(code, 0)
        self.assertTrue(result["vbo_internal_profile_accounting_passed"])
        self.assertFalse(result["passed"])

    def test_image_identity_mismatch_rejects(self):
        code, result = self.analyze(2, mutate_result=lambda r: r.update(eboot_sha256="0" * 64))
        self.assertNotEqual(code, 0)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
