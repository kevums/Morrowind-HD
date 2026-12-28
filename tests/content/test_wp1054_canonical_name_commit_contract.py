from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
TOOL = ROOT / "tools/stage_owned_goty_canonical_name_commit_wp1054.py"
RUNNER = ROOT / "scripts/run-owned-goty-canonical-name-commit-rpcs3-wp1054.ps1"
SENTINEL = Path("USRDIR/openmw/wp1054-canonical-name-commit.enabled")
REPORT = ROOT / "reports/content/wp1054-canonical-single-player-name-commit.json"
AUDIT = ROOT / "reports/dependencies/wp1054-product-requirements-audit.json"
ADR = ROOT / "docs/adr/0233-bound-headless-osk-name-fallback-to-rpcs3-diagnostics.md"


def load_tool():
    spec = importlib.util.spec_from_file_location("stage_wp1054", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CanonicalNameCommitContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_tool()
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")

    def test_stage_derives_from_wp1053_canonical_single_player(self) -> None:
        self.assertIn("wp1053-owned-goty-canonical-chargen-rpcs3-v3", self.source)
        self.assertIn('b"single-player\\n"', self.source)
        self.assertIn('"skip-menu=true"', self.source)
        self.assertIn('"new-game=true"', self.source)
        self.assertIn('if "start=" in config', self.source)

    def test_stage_adds_only_a_marked_rpc3_diagnostic_contract(self) -> None:
        self.assertEqual(self.module.SENTINEL_PATH, SENTINEL)
        self.assertIn("source = eboot if relative == EBOOT_PATH", self.source)
        self.assertIn("stage_files != 373", self.source)
        self.assertIn('"diagnostic_name_commit_enabled": True', self.source)
        self.assertIn('"rpcs3_only": True', self.source)
        self.assertIn('"physical_hardware_target": False', self.source)

    def test_runner_requires_real_osk_then_diagnostic_name_commit(self) -> None:
        self.assertIn("WP610_OSK_OPEN physical_keyboard=0", self.runner)
        self.assertIn("WP610_OSK_LOADED", self.runner)
        self.assertIn("WP610_OSK_UNLOADED", self.runner)
        self.assertIn("OPENMW_PS3_WP1054_OSK_AUTOCOMMIT", self.runner)
        self.assertIn("stage=name_committed bytes=7", self.runner)
        self.assertIn("stage=name_stage_advanced creation_stage=1", self.runner)
        self.assertIn("inherited_visible_world_result_sha256", self.runner)
        self.assertIn("wp1054_current_world_presentation_gate", self.runner)

    def test_runner_preserves_single_player_and_claim_boundaries(self) -> None:
        self.assertIn("'-ExpectedSessionMode', 'SinglePlayer'", self.runner)
        self.assertIn("wp1054_character_creation_completion_claimed = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)
        self.assertIn("race_dialog_expected_without_player_movement", self.runner)

    def test_accepted_runtime_proves_name_but_not_race_or_completion(self) -> None:
        runtime = self.report["accepted_composite_runtime"]
        self.assertTrue(self.report["passed"])
        self.assertEqual(runtime["world_draws"], 469)
        self.assertEqual(runtime["name_committed"], 1)
        self.assertEqual(runtime["name_stage_advanced"], 1)
        self.assertEqual(runtime["creation_stage"], 1)
        self.assertEqual(runtime["std_bad_alloc_count"], 0)
        self.assertFalse(self.report["open_gates"]["race_selection_reached"])
        self.assertFalse(self.report["open_gates"]["character_creation_complete"])

    def test_visible_world_inheritance_is_hash_pinned(self) -> None:
        runtime = self.report["accepted_composite_runtime"]
        self.assertEqual(
            runtime["inherited_result_sha256"],
            self.module.ACCEPTED_WORLD_RESULT_SHA256,
        )
        self.assertEqual(
            runtime["inherited_tty_sha256"],
            self.module.ACCEPTED_WORLD_TTY_SHA256,
        )
        self.assertTrue(runtime["inherited_nonblack_world_gate"])

    def test_delayed_readback_audio_collision_is_rejected(self) -> None:
        rejected = self.report["rejected_runtime_attempts"]
        self.assertEqual(len(rejected), 1)
        self.assertIn("boat_waves.wav", rejected[0]["rejection"])
        self.assertIn("std::bad_alloc", rejected[0]["rejection"])

    def test_audit_and_adr_keep_single_player_next_gate_explicit(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1055")
        self.assertTrue(self.audit["next_work"]["tes3mp_specific_work_parked"])
        self.assertIn("not a", self.adr)
        self.assertIn("physical PS3 proof", self.adr)
        self.assertIn("race dialog", self.adr)


if __name__ == "__main__":
    unittest.main()
