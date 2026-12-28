from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1106AtmosphereFrontFaceAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1106-base-morrowind-atmosphere-front-face-ab-rpcs3-0002/atmosphere-front-face-ab-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1106-atmosphere-front-face-ab.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1106-owned-base-morrowind-atmosphere-front-face-ab-rpcs3-v2/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 7)
        self.assertEqual(self.verification["checks_total"], 7)
        self.assertEqual(
            self.verification["classification"],
            "clockwise_front_with_production_depth_order_still_framebuffer_noop",
        )

    def test_corrected_ab_preserves_production_depth_order(self) -> None:
        record = self.verification["record"]
        self.assertEqual(record["changed_state"], "front_winding_only")
        self.assertEqual(record["late_depth_reassert_before_each_draw"], "1")
        self.assertEqual(record["source_front_winding"], "0")
        self.assertEqual(record["variant_front_winding"], "1")
        self.assertEqual(record["restored_front_winding"], "0")
        self.assertEqual(record["cloud_pass_affected"], "0")

    def test_clockwise_front_is_not_sufficient(self) -> None:
        framebuffer = self.verification["framebuffer"]
        self.assertEqual(framebuffer["changed_pixels"], 0)
        self.assertEqual(framebuffer["changed_rgb_bytes"], 0)
        self.assertEqual(
            framebuffer["control_sha256"], framebuffer["clockwise_sha256"]
        )
        self.assertFalse(self.verification["front_winding_only_is_sufficient"])
        self.assertFalse(self.report["decision"]["production_winding_repair_selected"])

    def test_first_iteration_is_explicitly_rejected(self) -> None:
        rejected = self.report["rejected_iteration"]
        self.assertFalse(rejected["accepted"])
        self.assertFalse(rejected["finding_used"])
        self.assertIn("late depth-test/LEQUAL", rejected["reason"])

    def test_release_disabled_scope_is_exact(self) -> None:
        self.assertTrue(self.stage["atmosphere_front_face_ab_enabled"])
        self.assertTrue(self.stage["late_depth_reassert_before_each_draw"])
        self.assertFalse(self.stage["cloud_pass_affected"])
        self.assertFalse(self.stage["production_repair_enabled"])
        self.assertIn("wp1106-atmosphere-front-face-ab.enabled", self.backend)
        self.assertIn("wp1106_atmosphere_front_face_gate_passed", self.runner)

    def test_world_and_hardware_boundaries_remain_open(self) -> None:
        panorama = self.report["panorama"]
        self.assertTrue(panorama["production_textured_land_visible"])
        self.assertTrue(panorama["buildings_visible"])
        self.assertFalse(panorama["atmosphere_background_visible"])
        self.assertFalse(panorama["foliage_established"])
        self.assertFalse(panorama["broad_world_complete"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])
        self.assertFalse(self.verification["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
