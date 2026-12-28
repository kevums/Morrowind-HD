from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1003CloudContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1003-cloud-contract-rpcs3-0001/cloud-contract-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1003-cloud-texture-uv-clip-contract.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1003-owned-goty-cloud-contract-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1003-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.sink = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertEqual(
            self.verification["classification"],
            "submitted_cloud_has_texture_vertex_uv_and_clip_signal_raster_compositing_boundary_remains",
        )

    def test_cloud_source_and_vertex_alpha_are_not_empty(self) -> None:
        contract = self.verification["cloud_contract"]
        self.assertEqual(contract["texture_alpha_nonzero"], 230797)
        self.assertEqual(contract["texture_alpha_zero"], 31347)
        self.assertEqual(contract["vertex_alpha_nonzero"], 49)

    def test_uv_and_clip_coverage_survive(self) -> None:
        contract = self.verification["cloud_contract"]
        self.assertEqual(contract["visible_triangles"], 21)
        self.assertEqual(contract["triangles"], 112)
        self.assertLess(contract["transformed_uv_min"][0], contract["transformed_uv_max"][0])
        self.assertLessEqual(contract["clipped_ndc_min"][0], -1.0)
        self.assertGreaterEqual(contract["clipped_ndc_max"][0], 1.0)

    def test_trace_is_release_disabled_and_captured(self) -> None:
        self.assertIn("wp1003-cloud-contract.enabled", self.stage["enabled_sentinels"])
        self.assertNotIn("wp1002-suppress-clouds.enabled", self.stage["enabled_sentinels"])
        self.assertIn("Wp1003CloudContractSentinelPath", self.sink)
        self.assertIn("static bool traced = false;", self.sink)
        self.assertIn("openmw_ps3_wp1003_cloud_contract.txt", self.runner)
        self.assertIn("'WP-1003'", self.runner)

    def test_claim_hardware_and_follow_on_boundaries(self) -> None:
        self.assertFalse(self.verification["cloud_pixels_claimed"])
        self.assertFalse(self.verification["correct_sky_rendering_claimed"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_boundary"]["wp1003_hardware_package_created"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1004")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])


if __name__ == "__main__":
    unittest.main()
