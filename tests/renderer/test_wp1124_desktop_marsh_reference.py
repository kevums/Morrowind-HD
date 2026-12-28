from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1124DesktopMarshReferenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1124-desktop-marsh-reference.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 15)
        self.assertEqual(self.report["checks_total"], 15)

    def test_desktop_reference_is_locked_and_replayable(self) -> None:
        desktop = self.report["desktop"]
        self.assertEqual(desktop["runtime_version"], "0.51.0")
        self.assertEqual(desktop["runtime_revision"], "f4bec41444")
        self.assertEqual(desktop["trace_frames"], 8817)
        self.assertEqual(desktop["trace_draws"], 542137)
        self.assertEqual(desktop["image"]["sha256"], "1a0fc11a8df15481b30e28d4ea910950be5ab54bef0ad16c8b850b531262cca7")
        self.assertEqual((desktop["image"]["width"], desktop["image"]["height"]), (1280, 720))

    def test_grey_horizon_is_reference_behavior(self) -> None:
        self.assertTrue(self.report["desktop_fog_colored_horizon_observed"])
        self.assertFalse(self.report["fog_colored_horizon_is_incorrect_proven"])
        self.assertGreaterEqual(self.report["desktop"]["image"]["pale_pixels"], 100_000)
        self.assertGreaterEqual(self.report["ps3"]["image"]["pale_pixels"], 100_000)

    def test_desktop_cloud_sky_is_not_the_flat_ps3_atmosphere(self) -> None:
        desktop = self.report["desktop"]["image"]
        ps3 = self.report["ps3"]["image"]
        self.assertGreaterEqual(desktop["top_sky_unique_colors"], 1_000)
        self.assertLessEqual(ps3["top_sky_unique_colors"], 4)
        self.assertTrue(self.report["desktop_cloud_texture_and_fog_gradient_observed"])
        self.assertTrue(self.report["ps3_flat_atmosphere_observed"])
        self.assertFalse(self.report["ps3_complete_cloud_sky"])

    def test_near_harvestable_fern_is_expected_but_not_activated(self) -> None:
        fern = self.report["expected_near_reference"]
        self.assertEqual(fern["id"], "flora_bc_fern_01")
        self.assertEqual(fern["record_type"], "CONT")
        self.assertLessEqual(fern["distance"], 2048.0)
        self.assertEqual(self.report["ps3"]["flora_bc_fern_01_activation_count"], 0)

    def test_extended_scenery_starves_near_mixed_detail(self) -> None:
        ps3 = self.report["ps3"]
        self.assertEqual(ps3["activation_count"], 192)
        self.assertEqual(ps3["near_activation_count"], 53)
        self.assertEqual(ps3["far_activation_count"], 139)
        self.assertEqual(ps3["non_visible_scenery_activation_count"], 0)
        self.assertTrue(self.report["near_mixed_detail_priority_gap_proven"])
        self.assertFalse(self.report["near_harvestable_foliage_rendering_proven"])

    def test_capture_fixture_and_claim_boundaries(self) -> None:
        capture = (ROOT / "scripts/capture-openmw-trace.ps1").read_text(encoding="utf-8")
        fixture = (ROOT / "tests/renderer/fixtures/wp1124-marsh-reference.omwscripts").read_text(encoding="utf-8")
        settings = (ROOT / "tests/renderer/fixtures/wp1124-marsh-reference/settings.cfg").read_text(encoding="utf-8")
        self.assertIn("marsh-reference", capture)
        self.assertIn("togglemenus", fixture)
        self.assertIn('changeweather "Bitter Coast Region" 1', fixture)
        self.assertIn("viewing distance = 2048", settings)
        self.assertIn("distant terrain = false", settings)
        self.assertFalse(self.report["broad_world_complete"])
        self.assertFalse(self.report["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
