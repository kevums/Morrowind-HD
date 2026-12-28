from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1002SkyPassAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (ROOT / "reports/runtime/wp1002-full-sky-rpcs3-0001/sky-pass-ab-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1002-atmosphere-cloud-pixel-isolation.json").read_text(
                encoding="utf-8"
            )
        )
        cls.pair = json.loads(
            (ROOT / "artifacts/diagnostics/wp1002-owned-goty-sky-pass-ab-rpcs3-v1/result.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1002-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertEqual(
            self.verification["classification"],
            "atmosphere_contributes_background_cloud_pass_has_no_observed_background_pixels",
        )

    def test_stage_and_native_pass_partition_is_exact(self) -> None:
        self.assertEqual(self.pair["normalized_common_payload_files"], 381)
        self.assertTrue(self.pair["owner_content_hashes_match"])
        self.assertEqual(
            self.verification["native_passes"],
            {"full-sky": [0, 2], "atmosphere-only": [0], "no-sky": []},
        )

    def test_atmosphere_contributes_and_cloud_background_does_not(self) -> None:
        pixels = self.verification["pixels"]
        self.assertEqual(pixels["exact_atmosphere_background_pixels"], 477615)
        self.assertEqual(pixels["cloud_changed_pixels_on_atmosphere_background"], 0)
        self.assertEqual(pixels["cloud_changed_pixels_total"], 6906)
        self.assertEqual(pixels["cloud_large_delta_pixels"], 1)

    def test_claim_and_hardware_boundaries(self) -> None:
        self.assertTrue(self.verification["cloud_submission_proved"])
        self.assertFalse(self.verification["cloud_background_contribution_observed"])
        self.assertFalse(self.verification["correct_sky_rendering_claimed"])
        self.assertFalse(self.report["hardware_boundary"]["wp1002_hardware_package_created"])

    def test_audit_selects_cloud_contract_capture_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1003")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1003")


if __name__ == "__main__":
    unittest.main()
