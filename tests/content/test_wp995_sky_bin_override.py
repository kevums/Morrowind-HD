from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp995SkyBinOverrideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp995-sky-bin-rpcs3-0001/"
                "sky-bin-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp995-sky-bin-override-census.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp995-owned-goty-sky-bin-rpcs3-v1/"
                "result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp995-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp995-ps3-sky-bin-override-census.patch"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(
            self.verification["classification"],
            "override_renderbin_details_does_not_reach_sky_leaves",
        )

    def test_override_is_active_and_release_disabled(self) -> None:
        self.assertEqual(self.verification["override"]["enabled"], 1)
        self.assertEqual(self.verification["override"]["route_native"], 1)
        self.assertEqual(self.verification["override"]["render_bin_mode"], 2)
        self.assertIn("wp995-sky-bin-override.enabled", self.overlay)
        self.assertIn("OVERRIDE_RENDERBIN_DETAILS", self.overlay)
        self.assertFalse(self.report["scope"]["release_default"])

    def test_sky_remains_outside_native_bridge(self) -> None:
        self.assertTrue(all(value == 0 for value in self.verification["sky"].values()))
        finding = self.report["finding"]
        self.assertFalse(finding["child_render_bin_replacement_supported_as_zero_leaf_cause"])
        self.assertFalse(finding["sky_bridge_blend_or_depth_rejection_observed"])

    def test_terrain_route_is_regression_free(self) -> None:
        terrain = self.verification["terrain"]
        self.assertEqual(terrain["terrain_base_leaves"], 16)
        self.assertEqual(terrain["terrain_base_submitted"], 16)
        self.assertEqual(terrain["terrain_blend_leaves"], 33)
        self.assertEqual(terrain["terrain_blend_submitted"], 33)

    def test_stage_and_hardware_boundaries(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-995")
        self.assertTrue(self.stage["wp994_compound_dbvt_bypass_retained"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_boundary"]["wp995_hardware_package_created"])

    def test_audit_selects_lifecycle_trace_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-996")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-996")


if __name__ == "__main__":
    unittest.main()
