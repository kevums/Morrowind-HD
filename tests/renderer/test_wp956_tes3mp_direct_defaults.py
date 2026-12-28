from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp956Tes3mpDirectDefaultsContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (
            ROOT / "tools/stage_owned_goty_tes3mp_direct_defaults_rpcs3_wp956.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-tes3mp-direct-defaults-rpcs3-wp956.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/dependencies/wp956-tes3mp-direct-defaults.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0135-prove-tes3mp-on-the-exact-repaired-engine.md"
        ).read_text(encoding="utf-8")

    def test_stage_reuses_exact_wp954_shared_engine(self) -> None:
        self.assertIn(
            "a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2",
            self.stage,
        )
        self.assertIn(
            "a79ee6a36751234d96fba049dce0f63ad904a5ac1b0974969ac9ededd73a3d84",
            self.stage,
        )
        self.assertIn('"source_work_package": "WP-954"', self.stage)

    def test_stage_changes_only_session_selection(self) -> None:
        self.assertIn('SESSION_DATA = b"tes3mp\\n"', self.stage)
        self.assertIn("expected_entries.pop(SINGLE_PLAYER_SENTINEL.as_posix())", self.stage)
        self.assertIn("if output_entries != expected_entries", self.stage)

    def test_stage_links_owner_content_without_packaging_it(self) -> None:
        self.assertIn("stage_wp805.verify_owned_content", self.stage)
        self.assertIn("stage_wp805.create_directory_link", self.stage)
        self.assertIn('"payload_manifest_excludes_game_content": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_runner_requires_stock_tes3mp_session(self) -> None:
        self.assertIn("'-ExpectedSessionMode', 'Tes3mp'", self.runner)
        self.assertIn("TES3MP_GAME_SHELL_CONFIG selected=1", self.runner)
        self.assertIn("TES3MP_GAME_SHELL_RESULT selected=1", self.runner)
        self.assertIn("tes3mp_session_gate_passed", self.runner)

    def test_runner_requires_shared_defaults_and_parse_traces(self) -> None:
        self.assertIn("openmw_ps3_wp954_defaults_settings_trace.txt", self.runner)
        self.assertIn("$defaultsStages.Count -eq 11", self.runner)
        self.assertIn("$defaultsValues[4] -eq 61004", self.runner)
        self.assertIn("$defaultsValues[10] -eq 483", self.runner)
        self.assertIn("$parseStages.Count -eq 30", self.runner)

    def test_runner_requires_owner_world_readback_but_claims_no_hardware(self) -> None:
        self.assertIn("owned_goty_visible_world_gate_passed", self.runner)
        self.assertIn("native_world_readback_passed", self.runner)
        self.assertIn("rpcs3_is_physical_ps3_evidence = $false", self.runner)

    def test_report_pins_accepted_rpcs3_evidence(self) -> None:
        rpcs3 = self.report["rpcs3"]
        self.assertTrue(rpcs3["gate_passed"])
        self.assertTrue(rpcs3["tes3mp_session_gate_passed"])
        self.assertEqual(rpcs3["defaults_trace_records"], 11)
        self.assertEqual(rpcs3["parse_trace_records"], 30)
        self.assertEqual(rpcs3["readback_world_region_nonblack_pixels"], 2069)
        self.assertTrue((ROOT / rpcs3["evidence"]).is_dir())

    def test_report_keeps_physical_gates_independent_and_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp956_hardware_package_created"])
        self.assertFalse(hardware["wp956_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])

    def test_adr_preserves_shared_engine_and_defers_cecha_b(self) -> None:
        self.assertIn("exact EBOOT", self.adr)
        self.assertIn("session/network", self.adr)
        self.assertIn("does not prove either mode on physical PS3", self.adr)
        self.assertIn("no CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
