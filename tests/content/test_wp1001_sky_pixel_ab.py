from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1001SkyPixelAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (ROOT / "reports/runtime/wp1001-sky-enabled-rpcs3-0002/sky-pixel-ab-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1001-native-sky-pixel-contribution.json").read_text(
                encoding="utf-8"
            )
        )
        cls.pair = json.loads(
            (ROOT / "artifacts/diagnostics/wp1001-owned-goty-sky-pixel-ab-rpcs3-v1/result.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1001-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertEqual(
            self.verification["classification"],
            "native_sky_route_has_reproducible_background_pixel_contribution",
        )

    def test_pair_differs_only_by_sky_route_sentinel(self) -> None:
        self.assertEqual(self.pair["common_payload_files"], 381)
        self.assertEqual(
            self.pair["only_stage_difference"],
            "USRDIR/openmw/wp967-route-sky.enabled",
        )
        self.assertTrue(self.pair["owner_content_hashes_match"])
        self.assertFalse(self.pair["physical_hardware_target"])

    def test_background_contribution_is_large_and_reproducible(self) -> None:
        pixels = self.verification["pixels"]
        self.assertEqual(pixels["changed_pixels"], 897861)
        self.assertEqual(pixels["dominant_background_delta_pixels"], 477615)
        self.assertEqual(pixels["dominant_enabled_rgb"], [206, 227, 255])
        self.assertEqual(pixels["dominant_suppressed_rgb"], [245, 235, 224])
        self.assertLessEqual(pixels["clean_repeat_baseline_changed_pixels"], 1000)

    def test_intermittent_anomaly_and_claim_boundaries_are_retained(self) -> None:
        self.assertEqual(self.verification["pixels"]["intermittent_yellow_frame_pixels"], 128)
        self.assertFalse(self.verification["cloud_pixel_contribution_independently_proved"])
        self.assertFalse(self.verification["correct_sky_rendering_claimed"])
        self.assertFalse(self.report["hardware_boundary"]["wp1001_hardware_package_created"])

    def test_audit_selects_per_pass_ab_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1002")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1002")


if __name__ == "__main__":
    unittest.main()
