from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp957-owned-goty-graphics-quality-rpcs3-0003"


class Wp957GraphicsQualityPresetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policy = (
            ROOT / "platform/ps3/renderer/GraphicsQualityPolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.combined = (
            ROOT / "platform/ps3/renderer/CombinedLoadPerformancePolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.input_cpp = (
            ROOT / "platform/ps3/input/PreGameInput.cpp"
        ).read_text(encoding="utf-8")
        cls.page = (
            ROOT / "platform/ps3/input/PreGamePage.cpp"
        ).read_text(encoding="utf-8")
        cls.automation = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.runtime = (
            ROOT / "platform/ps3/renderer/OpenMwPerformanceRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp957-ps3-graphics-quality-water-cadence.patch"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_graphics_quality_rpcs3_wp957.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-graphics-quality-rpcs3-wp957.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp957-first-class-graphics-quality-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp957-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )

    def test_three_preset_contract_is_explicit(self) -> None:
        for token in (
            "Performance = 0",
            "Balanced",
            "Quality",
            "return { 1, 50, 4, false }",
            "return { 2, 75, 2, true }",
            "return { 3, 100, 1, true }",
        ):
            self.assertIn(token, self.policy)
        self.assertIn("std::min", self.combined)
        self.assertIn("std::max", self.combined)
        self.assertIn("result.waterRippleUpdateDivisor = 4", self.combined)

    def test_saved_v5_migrates_all_older_records_to_balanced(self) -> None:
        for token in (
            "StereoLayoutsRecordVersion = 4",
            "RecordVersion = 5",
            "GraphicsQualityMask = 0xc0U",
            "version != StereoLayoutsRecordVersion",
            "decoded.graphicsQuality",
        ):
            self.assertIn(token, self.input_cpp)
        self.assertIn("PreGamePageRow::GraphicsQuality", self.page)

    def test_automation_traverses_the_added_row(self) -> None:
        self.assertIn("AutomationFocusGraphicsQualityFrame = 30", self.automation)
        self.assertIn("AutomationFocusFilterFrame = 40", self.automation)
        self.assertIn("AutomationFocusStartFrame = 60", self.automation)

    def test_live_water_consumer_is_ps3_only_and_preserves_elapsed_time(self) -> None:
        for token in (
            "setPs3WaterRippleUpdateDivisor",
            "setPs3RippleUpdateDivisor",
            "mPs3RippleAccumulatedDt += dt",
            "mSimulation->update(mPs3RippleAccumulatedDt)",
            "#if defined(__PSL1GHT__)",
        ):
            self.assertIn(token, self.overlay)
        self.assertIn("water_ripple_divisor=%u", self.runtime)
        self.assertIn("OPENMW_PS3_GRAPHICS_QUALITY_APPLIED", self.runtime)

    def test_stage_and_runner_lock_the_exact_rpcs3_image(self) -> None:
        exact_hash = "05c148640f865c2d0e53087503a94bb4ad60c252700164ba257a2e7242cf5dfa"
        self.assertIn(exact_hash, self.stager)
        self.assertIn(exact_hash, self.runner)
        self.assertIn('"physical_ps3_evidence": False', self.stager)
        self.assertIn("graphics_quality=1", self.runner)
        self.assertIn("water_ripple_divisor=2", self.runner)

    def test_accepted_rpcs3_evidence_reaches_live_consumer_and_cabin(self) -> None:
        self.assertTrue(self.result["wp957_gate_passed"])
        self.assertTrue(self.result["balanced_selection_handoff_observed"])
        self.assertTrue(self.result["balanced_live_consumer_observed"])
        self.assertTrue(self.result["owned_goty_all_masters_loaded"])
        self.assertTrue(self.result["cell_activation_observed"])
        self.assertEqual(self.result["native_world_present_world_draws"], 15)
        self.assertEqual(self.result["native_world_readback_width"], 1280)
        self.assertEqual(self.result["native_world_readback_height"], 720)
        self.assertEqual(self.result["native_world_readback_nonblack_pixels"], 8742)
        self.assertEqual(
            self.result["native_world_readback_world_region_nonblack_pixels"], 2077
        )

    def test_report_keeps_physical_gates_open_and_creates_no_package(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp957_hardware_package_created"])
        self.assertFalse(hardware["wp957_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])

    def test_full_product_audit_keeps_all_requirements_and_open_gaps(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        by_id = {entry["id"]: entry for entry in self.audit["audit"]}
        self.assertEqual(by_id["REQ-SCALABLE-GRAPHICS"]["result"], "partial")
        self.assertIn(
            "reports/renderer/wp957-first-class-graphics-quality-presets.json",
            by_id["REQ-SCALABLE-GRAPHICS"]["evidence"],
        )
        self.assertEqual(by_id["REQ-TES3MP"]["result"], "partial")
        self.assertEqual(by_id["REQ-CECHA-B"]["result"], "not_implemented")


if __name__ == "__main__":
    unittest.main()
