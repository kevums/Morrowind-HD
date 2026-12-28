from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1122ExtendedTerrainRingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1122-base-morrowind-extended-terrain-ring-v1-rpcs3-0003/extended-terrain-ring-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1122-extended-terrain-ring.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 16)
        self.assertEqual(self.verification["checks_total"], 16)
        self.assertEqual(self.verification, self.report)

    def test_probe_registers_the_exact_five_by_five_land_ring(self) -> None:
        self.assertTrue(self.verification["checks"]["extended_ring_marker_exact"])
        self.assertTrue(self.verification["checks"]["extended_grid_policy_exact"])
        self.assertTrue(
            self.verification["checks"]["twenty_five_land_cells_registered"]
        )
        self.assertTrue(
            self.verification["probe"]["local_extended_ring_gate_passed"]
        )

    def test_pale_horizon_does_not_follow_the_ring_width(self) -> None:
        control = self.verification["control"]["image_metrics"]
        probe = self.verification["probe"]["image_metrics"]
        self.assertEqual(control["pale_horizon_first_row"], probe["pale_horizon_first_row"])
        self.assertEqual(control["pale_horizon_last_row"], probe["pale_horizon_last_row"])
        self.assertEqual(control["pale_horizon_row_span"], probe["pale_horizon_row_span"])
        self.assertLessEqual(abs(self.verification["pale_horizon_pixel_delta"]), 1_000)
        self.assertFalse(self.verification["terrain_ring_radius_is_pale_horizon_owner"])
        self.assertTrue(self.verification["pale_horizon_discontinuity_present"])

    def test_near_world_remains_visible(self) -> None:
        for run in (self.verification["control"], self.verification["probe"]):
            self.assertGreaterEqual(run["image_metrics"]["dark_world_pixels"], 350_000)
            self.assertGreaterEqual(
                run["image_metrics"]["bottom_quarter_dark_world_pixels"], 200_000
            )
            self.assertEqual(run["ground_cover_activation_count"], 34)
            self.assertEqual(run["forbidden_distant_activation_count"], 0)

    def test_memory_cost_prevents_promotion(self) -> None:
        self.assertEqual(self.verification["minimum_available_byte_delta"], -6_291_456)
        self.assertLess(
            self.verification["probe"]["minimum_available_bytes"], 8 * 1024 * 1024
        )
        self.assertGreaterEqual(
            self.verification["probe"]["minimum_available_bytes"], 8_000_000
        )
        self.assertGreaterEqual(
            self.verification["probe"]["simulation_fps_average"], 30.0
        )
        self.assertFalse(self.verification["extended_terrain_ring_promoted"])

    def test_packaging_and_runner_guards_lock_the_probe_eboot(self) -> None:
        package_script = (
            ROOT / "scripts/package-openmw-nativepack-wp1122.sh"
        ).read_text(encoding="utf-8")
        self.assertIn(self.verification["probe_raw_openmw_sha256"], package_script)
        self.assertIn('[[ "${opd_size}" == "280578" ]]', package_script)
        self.assertIn("retainNearPosition.*clone", package_script)
        for name in (
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
        ):
            runner = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1122Stage", runner)
            self.assertIn(self.verification["probe_eboot_sha256"], runner)

    def test_overlay_and_claims_remain_diagnostic(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1122-ps3-extended-terrain-ring.patch"
        ).read_text(encoding="utf-8")
        self.assertIn("ps3ExteriorActiveGridRadius = 2", overlay)
        self.assertIn("WP1122_EXTENDED_TERRAIN_RING", overlay)
        self.assertIn("land_only=1", overlay)
        self.assertIn("release_default=0", overlay)
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(
            self.verification["single_player_start_to_visible_world_gate_complete"]
        )
        self.assertFalse(
            self.verification["tes3mp_start_to_visible_world_gate_complete"]
        )
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
