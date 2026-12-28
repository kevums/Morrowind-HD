from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp987DominantShapeAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.sink_header = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp"
        ).read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_dominant_shape_suppression_rpcs3_wp987.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_dominant_shape_ab_rpcs3_wp987.py"
        ).read_text(encoding="utf-8")
        cls.control_stage = json.loads(
            (
                ROOT / "artifacts/diagnostics/"
                "wp987-owned-goty-dominant-shape-control-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.suppressed_stage = json.loads(
            (
                ROOT / "artifacts/diagnostics/"
                "wp987-owned-goty-dominant-shape-suppressed-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.verification = json.loads(
            (
                ROOT / "reports/runtime/"
                "wp987-dominant-shape-suppressed-rpcs3-0003/verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp987-dominant-shape-ab.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp987-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0166-isolate-dominant-shipwreck-like-shape.md"
        ).read_text(encoding="utf-8")

    def test_release_disabled_modes_are_mutually_exclusive(self) -> None:
        self.assertIn("Wp987DominantShapeMode::Disabled", self.sink)
        self.assertIn("Wp987DominantShapeMode::Control", self.sink)
        self.assertIn("Wp987DominantShapeMode::Suppress", self.sink)
        self.assertIn(
            "(suppression != nullptr) == (control != nullptr)", self.sink
        )
        self.assertIn("wp987-dominant-shape-control.enabled", self.stager)
        self.assertIn("wp987-dominant-shape-suppression.enabled", self.stager)

    def test_only_exact_perspective_worldlit_shape_is_targeted(self) -> None:
        for token in (
            "Wp987TargetVertexCount = 3004",
            "Wp987TargetTriangleCount = 2509",
            "worldProgram",
            "EnvironmentRouteCategory::None",
            "std::fabs(packet.projection[15]) < 0.00001f",
            "geometryPlan.indexCount / 3U == Wp987TargetTriangleCount",
        ):
            self.assertIn(token, self.sink)
        self.assertIn("finishWp987DominantShapeSuppression()", self.sink_header)

    def test_control_submits_and_suppression_returns_before_backend(self) -> None:
        suppression = self.sink.index(
            "wp987Mode == Wp987DominantShapeMode::Suppress"
        )
        backend = self.sink.index("if (!mBackend.submit(packet))", suppression)
        self.assertLess(suppression, backend)
        self.assertIn("++wp987State.targetSubmitted", self.sink)
        self.assertIn("++wp987State.nonTargetSubmitted", self.sink)
        self.assertIn("nonTargetSubmitted + targetSubmitted + suppressed", self.sink)

    def test_readback_wait_and_capture_are_end_to_end(self) -> None:
        self.assertIn("DominantShapeControlSentinelPath", self.device)
        self.assertIn("DominantShapeSuppressionReadyMarkerPath", self.device)
        self.assertIn("mDoorTransitionReadbackWaitForWp987", self.device)
        self.assertIn("wait_for_wp987=%u", self.device)
        self.assertIn("dominant-shape-suppression-ready.txt", self.runner)
        self.assertIn("'WP-987'", self.runner)

    def test_same_native_image_and_owner_only_stage_variants(self) -> None:
        for stage, variant in (
            (self.control_stage, "control"),
            (self.suppressed_stage, "suppressed"),
        ):
            self.assertEqual(stage["work_package"], "WP-987")
            self.assertEqual(stage["stage_files"], 382)
            self.assertEqual(stage["dominant_shape_suppression_variant"], variant)
            self.assertEqual(
                stage["eboot_sha256"],
                "e1bc25eaa1e731c871ce16acf4d15ac680f9f2cb40ae92ca992013443939ea23",
            )
            self.assertTrue(stage["owner_content_linked_not_copied"])
            self.assertTrue(stage["rpcs3_only"])
            self.assertFalse(stage["physical_hardware_target"])

    def test_verifier_accepts_bounded_inference_and_rejects_strict_ab(self) -> None:
        self.assertIn("strict_pixel_ab_rejected_for_timing_confound", self.verifier)
        self.assertTrue(self.verification["passed"])
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertFalse(self.verification["strict_pixel_ab_accepted"])
        self.assertEqual(self.verification["control_observed_sources"], 49)
        self.assertEqual(self.verification["suppressed_observed_sources"], 51)
        self.assertEqual(
            self.verification["raster"]["control_upper_left_dark_lt45"], 46948
        )
        self.assertEqual(
            self.verification["raster"]["suppressed_upper_left_dark_lt45"], 6728
        )

    def test_audit_and_hardware_boundaries_select_static_wp988(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-988")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-988")
        self.assertFalse(self.report["finding"]["strict_pixel_ab_accepted"])
        self.assertFalse(self.report["finding"]["malformed_exterior_repaired"])
        self.assertFalse(self.report["finding"]["valid_geometry_deletion_adopted"])
        self.assertFalse(self.report["hardware_boundary"]["wp987_hardware_package_created"])
        self.assertFalse(self.report["hardware_boundary"]["wp987_hardware_test_requested"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])
        self.assertIn("must not be permanently suppressed", self.adr)


if __name__ == "__main__":
    unittest.main()
