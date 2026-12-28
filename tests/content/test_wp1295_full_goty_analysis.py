"""Behavioral gates for expansion reintegration and immutable inherited evidence."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/analyze_full_goty_wp1295.py"
spec = importlib.util.spec_from_file_location("goty_analysis", TOOL)
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


class FullGotyAnalysis(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.stage = root / "stage-root"
        self.evidence = root / "evidence"
        self.evidence.mkdir()
        self.cfg = self.stage / "stage/USRDIR/openmw/openmw.cfg"
        self.cfg.parent.mkdir(parents=True)
        self.eboot = self.stage / "stage/USRDIR/EBOOT.BIN"
        self.eboot.write_bytes(b"independent image fixture")
        self.identity = analysis.sha(self.eboot)
        self.cfg.write_text("\n".join(
            ["content=" + x for x in analysis.MASTERS]
            + ["fallback-archive=" + x for x in analysis.ARCHIVES]) + "\n")
        self.stage_result = {
            "fixture_work_package": "WP-1295-FULL-GOTY-REINTEGRATION",
            "config_sha256": analysis.sha(self.cfg),
        }
        self.inherited = {
            "eboot_sha256": self.identity, "native_world_active_observed": True,
            "production_gate_passed": True, "passed": True,
            "fatal_lines": 0, "cell_enomem_lines": 0,
            "memory_floor_passed": True, "minimum_available_bytes": 15000000,
            "memory_floor_bytes": 12582912, "total_object_instances_accepted": 108,
        }
        self.tty = "\n".join(
            ["Adding BSA archive /owned/" + x for x in analysis.ARCHIVES]
            + ["Loading content file " + x for x in analysis.MASTERS]
            + ["memory available=15000000"])
        (self.evidence / "RPCS3.log").write_text("Emulator fixture\n")

    def evaluate(self, exit_code=0):
        (self.stage / "result.json").write_text(json.dumps(self.stage_result))
        inherited = self.evidence / "result.json"
        inherited.write_text(json.dumps(self.inherited))
        before = inherited.read_bytes()
        (self.evidence / "TTY.log").write_text(self.tty)
        result = analysis.analyze(self.stage, self.evidence, exit_code,
                                  expected_eboot=self.identity)
        self.assertEqual(before, inherited.read_bytes())
        self.assertEqual(hashlib.sha256(before).hexdigest(), result["inherited_result_sha256"])
        return result

    def test_full_fixture_passes_without_expansion_gameplay_claim(self):
        result = self.evaluate()
        self.assertTrue(result["passed"])
        self.assertFalse(result["full_expansion_gameplay_validated"])
        self.assertFalse(result["physical_ps3_evidence"])

    def test_missing_expansion_registration_fails(self):
        self.cfg.write_text(self.cfg.read_text().replace("content=Tribunal.esm\n", ""))
        self.stage_result["config_sha256"] = analysis.sha(self.cfg)
        result = self.evaluate()
        self.assertFalse(result["checks"]["all_masters_registered_in_order"])
        self.assertFalse(result["passed"])

    def test_missing_load_or_archive_announcement_fails(self):
        for missing in ("Loading content file Bloodmoon.esm", "Adding BSA archive /owned/Tribunal.bsa"):
            with self.subTest(missing=missing):
                original = self.tty
                self.tty = self.tty.replace(missing, "")
                self.assertFalse(self.evaluate()["passed"])
                self.tty = original

    def test_changed_image_and_config_are_rejected(self):
        self.eboot.write_bytes(b"wrong image")
        self.cfg.write_text(self.cfg.read_text() + "viewing distance=99999\n")
        result = self.evaluate()
        self.assertFalse(result["checks"]["exact_image"])
        self.assertFalse(result["checks"]["config_identity"])

    def test_inherited_exit_failure_and_passed_failure_survive(self):
        self.assertFalse(self.evaluate(exit_code=1)["passed"])
        self.inherited["passed"] = False
        self.assertFalse(self.evaluate()["passed"])

    def test_rpcs3_only_enomem_cannot_pass(self):
        (self.evidence / "RPCS3.log").write_text("sys_mmapper_allocate_shared_memory failed CELL_ENOMEM\n")
        result = self.evaluate()
        self.assertFalse(result["passed"])
        self.assertEqual(len(result["rpcs3_allocation_faults"]), 1)

    def test_memory_failure_is_preserved(self):
        self.inherited["memory_floor_passed"] = False
        self.assertFalse(self.evaluate()["passed"])

    def test_emulator_freeze_survives_overwritten_tty_fault_counter(self):
        (self.evidence / "RPCS3.log").write_text(
            "VM: Access violation reading location 0x10\nSYS: Emulation has been frozen!\n")
        self.inherited["fatal_lines"] = 0
        result = self.evaluate()
        self.assertFalse(result["passed"])
        self.assertFalse(result["checks"]["no_emulator_faults"])
        self.assertEqual(len(result["emulator_faults"]), 2)

    def test_missing_emulator_log_is_rejected(self):
        (self.evidence / "RPCS3.log").unlink()
        self.assertFalse(self.evaluate()["passed"])

    def test_cli_refuses_overwrite(self):
        self.evaluate()
        target = self.evidence / "wp1295-full-goty-result.json"
        target.write_bytes(b"preserved original analysis")
        inherited_before = (self.evidence / "result.json").read_bytes()
        run = subprocess.run([sys.executable, str(TOOL), "--stage", str(self.stage),
                              "--evidence", str(self.evidence), "--base-exit-code", "0",
                              "--expected-eboot", self.identity], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(target.read_bytes(), b"preserved original analysis")
        self.assertEqual((self.evidence / "result.json").read_bytes(), inherited_before)


if __name__ == "__main__":
    unittest.main()
