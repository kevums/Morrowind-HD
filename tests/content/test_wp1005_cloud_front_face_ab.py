from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1005CloudFrontFaceAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1005-cloud-front-face-control-rpcs3-0001/cloud-front-face-ab-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1005-cloud-front-face-compensation-ab.json"
            ).read_text(encoding="utf-8")
        )
        cls.pair = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1005-owned-goty-cloud-front-face-ab-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp1005-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertEqual(
            self.verification["classification"],
            "front_face_compensation_restores_21_cloud_raster_candidates_frame_delta_confounded_by_dynamic_sky",
        )

    def test_pair_differs_only_by_compensation_sentinel(self) -> None:
        self.assertEqual(self.pair["normalized_common_payload_files"], 385)
        self.assertTrue(self.pair["owner_content_hashes_match"])
        self.assertEqual(
            self.pair["variant_stage_differences"],
            {
                "control": [],
                "compensated": [
                    "USRDIR/openmw/wp1005-cloud-front-face-compensation.enabled"
                ],
            },
        )

    def test_compensation_restores_all_visible_candidates(self) -> None:
        pair = self.verification["raster_pair"]
        self.assertEqual(pair["control"]["culled"], 21)
        self.assertEqual(pair["control"]["raster_candidates"], 0)
        self.assertEqual(pair["compensated"]["culled"], 0)
        self.assertEqual(pair["compensated"]["raster_candidates"], 21)
        self.assertEqual(pair["compensated"]["raster_alpha_candidates"], 21)

    def test_frame_delta_is_not_overclaimed(self) -> None:
        self.assertEqual(self.verification["pixels"]["changed_pixels"], 911495)
        self.assertTrue(self.verification["raster_candidate_repair_proved"])
        self.assertFalse(self.verification["cloud_framebuffer_contribution_proved"])
        self.assertTrue(self.verification["same_run_frozen_state_pixel_ab_required"])
        self.assertFalse(self.verification["physical_ps3_evidence"])

    def test_audit_selects_frozen_same_run_ab_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1006")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["hardware_boundary"]["wp1005_hardware_package_created"])
        self.assertIn("openmw_ps3_wp1005_cloud_front_face.txt", self.runner)
        self.assertIn("'WP-1005'", self.runner)


if __name__ == "__main__":
    unittest.main()
