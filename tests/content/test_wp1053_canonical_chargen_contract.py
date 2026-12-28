from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
TOOL = ROOT / "tools" / "stage_owned_goty_canonical_chargen_wp1053.py"
RUNNER = ROOT / "scripts" / "run-owned-goty-canonical-chargen-rpcs3-wp1053.ps1"
SENTINEL = Path("USRDIR/openmw/wp1053-osk-container-reservation.enabled")
REPORT = ROOT / "reports/content/wp1053-canonical-single-player-osk-memory.json"
AUDIT = ROOT / "reports/dependencies/wp1053-product-requirements-audit.json"
ADR = ROOT / "docs/adr/0232-reserve-bounded-ps3-osk-memory-before-content-load.md"


def load_tool():
    spec = importlib.util.spec_from_file_location("stage_wp1053", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CanonicalChargenContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_tool()
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")

    def test_stage_derives_from_canonical_single_player_new_game(self) -> None:
        self.assertIn("wp1052-owned-goty-canonical-new-game-rpcs3-v2", self.source)
        self.assertIn('b"single-player\\n"', self.source)
        self.assertIn('"skip-menu=true"', self.source)
        self.assertIn('"new-game=true"', self.source)
        self.assertIn('if "start=" in config', self.source)

    def test_stage_replaces_only_eboot_and_adds_identity_sentinel(self) -> None:
        self.assertEqual(self.module.SENTINEL_PATH, SENTINEL)
        self.assertIn("source = eboot if relative == EBOOT_PATH", self.source)
        self.assertIn("relative == DELAYED_READBACK_SENTINEL", self.source)
        self.assertIn("stage_files != 372", self.source)
        self.assertIn("early_osk_container_reservation_expected", self.source)
        self.assertIn("osk_container_reused_until_sdl_shutdown", self.source)
        self.assertIn("wp1052_delayed_readback_removed", self.source)

    def test_runner_requires_real_osk_load_without_late_allocation_failure(self) -> None:
        self.assertIn("stage=reserved bytes=2097152", self.runner)
        self.assertIn("WP610_OSK_OPEN physical_keyboard=0", self.runner)
        self.assertIn("WP610_OSK_LOADED", self.runner)
        self.assertIn("WP610_OSK_OPEN_FAILED", self.runner)
        self.assertIn("$openFailedCount -eq 0", self.runner)
        self.assertIn("Loading cell Imperial Prison Ship", self.runner)

    def test_claim_boundary_remains_explicit(self) -> None:
        self.assertIn("wp1053_name_commit_claimed = $false", self.runner)
        self.assertIn("wp1053_chargen_completion_claimed = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)

    def test_accepted_runtime_records_combined_world_audio_and_osk_pass(self) -> None:
        runtime = self.report["accepted_runtime"]
        self.assertTrue(self.report["passed"])
        self.assertEqual(runtime["world_draws"], 469)
        self.assertEqual(runtime["osk_loaded"], 1)
        self.assertEqual(runtime["osk_open_failed"], 0)
        self.assertEqual(runtime["std_bad_alloc_count"], 0)
        self.assertFalse(self.report["open_gates"]["player_name_committed"])

    def test_audit_preserves_full_product_and_single_player_priority(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertTrue(self.audit["next_work"]["tes3mp_specific_work_parked"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1054")

    def test_adr_marks_emulator_and_hardware_boundaries(self) -> None:
        self.assertIn("not proof that physical PS3 firmware accepts", self.adr)
        self.assertIn("a player name committed", self.adr)


if __name__ == "__main__":
    unittest.main()
