from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1004CloudRasterCandidatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1004-cloud-raster-candidates-rpcs3-0001/cloud-raster-candidates-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1004-cloud-raster-candidate-cull-classification.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1004-owned-goty-cloud-raster-candidates-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp1004-product-requirements-audit.json"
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
            "all_clip_surviving_cloud_triangles_back_culled_zero_raster_candidates",
        )

    def test_resolved_cull_and_window_winding_are_exact(self) -> None:
        raster = self.verification["raster_contract"]
        self.assertEqual(raster["cull_mode"], "back")
        self.assertEqual(raster["front_winding"], "counter_clockwise")
        self.assertEqual(raster["visible_triangles"], 21)
        self.assertEqual(raster["window_clockwise"], 21)
        self.assertEqual(raster["window_counter_clockwise"], 0)

    def test_all_alpha_bearing_visible_triangles_are_culled(self) -> None:
        raster = self.verification["raster_contract"]
        self.assertEqual(raster["front_facing"], 0)
        self.assertEqual(raster["back_facing"], 21)
        self.assertEqual(raster["culled"], 21)
        self.assertEqual(raster["raster_candidates"], 0)
        self.assertEqual(raster["visible_alpha_triangles"], 21)
        self.assertEqual(raster["raster_alpha_candidates"], 0)

    def test_trace_is_release_disabled_and_captured(self) -> None:
        sentinels = self.stage["enabled_sentinels"]
        self.assertIn("wp1004-cloud-raster-candidates.enabled", sentinels)
        self.assertNotIn("wp1002-suppress-clouds.enabled", sentinels)
        self.assertIn("Wp1004CloudRasterCandidatesSentinelPath", self.sink)
        self.assertIn("windowSignedArea = -0.5f * ndcSignedAreaTwice;", self.sink)
        self.assertIn("openmw_ps3_wp1004_cloud_raster_candidates.txt", self.runner)
        self.assertIn("'WP-1004'", self.runner)

    def test_claim_hardware_and_follow_on_boundaries(self) -> None:
        self.assertFalse(self.verification["cloud_pixels_claimed"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertTrue(
            self.report["classification"]["culling_explains_zero_cloud_raster_candidates"]
        )
        self.assertFalse(self.report["hardware_boundary"]["wp1004_hardware_package_created"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1005")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])


if __name__ == "__main__":
    unittest.main()
