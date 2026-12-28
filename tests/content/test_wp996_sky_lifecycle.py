from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp996SkyLifecycleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (ROOT / "reports/runtime/wp996-sky-lifecycle-rpcs3-0001/sky-lifecycle-verification.json").read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp996-sky-lifecycle-cull-boundary.json").read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (ROOT / "artifacts/diagnostics/wp996-owned-goty-sky-lifecycle-rpcs3-v1/result.json").read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp996-product-requirements-audit.json").read_text(encoding="utf-8")
        )
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp996-ps3-sky-lifecycle-trace.patch"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 13)
        self.assertEqual(self.verification["checks_total"], 13)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(
            self.verification["classification"],
            "populated_enabled_mask_visible_sky_still_zero_in_environment_census",
        )

    def test_sky_is_created_enabled_populated_and_attached(self) -> None:
        lifecycle = self.verification["lifecycle"]
        self.assertEqual(lifecycle["records"], 300)
        self.assertEqual(lifecycle["created"], 1)
        self.assertEqual(lifecycle["enabled"], 1)
        self.assertEqual(lifecycle["early_children"], 6)
        self.assertEqual(lifecycle["sky_children"], 1)
        self.assertEqual(lifecycle["root_children"], 1)

    def test_mono_and_stereo_masks_include_sky(self) -> None:
        lifecycle = self.verification["lifecycle"]
        self.assertEqual(lifecycle["early_mask"], 0x20)
        self.assertEqual(lifecycle["sky_mask"], 0x20)
        self.assertEqual(lifecycle["camera_cull"] & 0x20, 0x20)
        self.assertEqual(lifecycle["camera_left"] & 0x20, 0x20)
        self.assertEqual(lifecycle["camera_right"] & 0x20, 0x20)

    def test_sky_census_zero_and_terrain_regression_free(self) -> None:
        self.assertTrue(all(value == 0 for value in self.verification["sky"].values()))
        terrain = self.verification["terrain"]
        self.assertEqual(terrain["terrain_base_leaves"], 16)
        self.assertEqual(terrain["terrain_base_submitted"], 16)
        self.assertEqual(terrain["terrain_blend_leaves"], 33)
        self.assertEqual(terrain["terrain_blend_submitted"], 33)

    def test_release_and_hardware_boundaries(self) -> None:
        self.assertIn("wp996-sky-lifecycle.enabled", self.overlay)
        self.assertFalse(self.report["scope"]["release_default"])
        self.assertNotIn("wp995-sky-bin-override.enabled", self.stage["enabled_sentinels"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_boundary"]["wp996_hardware_package_created"])

    def test_audit_selects_callback_topology_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-997")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-997")


if __name__ == "__main__":
    unittest.main()
