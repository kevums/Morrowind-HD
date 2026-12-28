from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1123ClearBackgroundProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1123-base-morrowind-clear-background-probe-v1-rpcs3-0002/clear-background-probe-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1123-clear-background-probe.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 16)
        self.assertEqual(self.verification["checks_total"], 16)
        self.assertEqual(self.verification, self.report)

    def test_exact_pale_band_is_replaced_by_exact_magenta_clear(self) -> None:
        control = self.verification["control"]["exact_color_metrics"]
        probe = self.verification["probe"]["exact_color_metrics"]
        self.assertEqual(control["exact_cloudy_day_fog_pixels"], 112_303)
        self.assertEqual(control["exact_magenta_pixels"], 0)
        self.assertEqual(probe["exact_cloudy_day_fog_pixels"], 0)
        self.assertEqual(probe["exact_magenta_pixels"], 112_524)
        self.assertEqual((control["fog_first_row"], control["fog_last_row"]), (312, 425))
        self.assertEqual((probe["magenta_first_row"], probe["magenta_last_row"]), (312, 425))

    def test_pixel_owner_is_clear_not_fogged_geometry(self) -> None:
        self.assertTrue(self.verification["pale_horizon_clear_buffer_owned"])
        self.assertFalse(self.verification["pale_horizon_fogged_geometry_owned"])
        self.assertFalse(self.verification["pale_horizon_atmosphere_geometry_owned"])
        self.assertTrue(self.verification["transparent_water_inherits_clear_background"])

    def test_near_world_and_resource_bounds_remain_intact(self) -> None:
        for run in (self.verification["control"], self.verification["probe"]):
            self.assertGreaterEqual(run["image_metrics"]["bottom_quarter_dark_world_pixels"], 200_000)
            self.assertEqual(run["ground_cover_activation_count"], 34)
            self.assertEqual(run["forbidden_distant_activation_count"], 0)
            self.assertGreaterEqual(run["minimum_available_bytes"], 8 * 1024 * 1024)
            self.assertGreaterEqual(run["simulation_fps_average"], 30.0)

    def test_packaging_and_runner_guards_lock_the_probe(self) -> None:
        package_script = (ROOT / "scripts/package-openmw-nativepack-wp1123.sh").read_text(encoding="utf-8")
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
            self.assertIn("$wp1123Stage", runner)
            self.assertIn(self.verification["probe_eboot_sha256"], runner)

    def test_overlay_is_diagnostic_only(self) -> None:
        overlay = (ROOT / "overlays/openmw-0.51.0/wp1123-ps3-clear-background-probe.patch").read_text(encoding="utf-8")
        self.assertIn("WP1123_CLEAR_BACKGROUND_PROBE", overlay)
        self.assertIn("clear_rgb=255,0,255", overlay)
        self.assertIn("fog_state_preserved=1", overlay)
        self.assertIn("release_default=0", overlay)
        self.assertFalse(self.verification["clear_background_visibility_is_itself_incorrect_proven"])
        self.assertFalse(self.verification["missing_opaque_coverage_root_cause_proven"])

    def test_broad_and_hardware_claims_remain_open(self) -> None:
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.verification["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
