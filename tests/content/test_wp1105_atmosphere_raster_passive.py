from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1105AtmosphereRasterPassiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1105-base-morrowind-atmosphere-raster-passive-rpcs3-0003/atmosphere-raster-passive-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1105-atmosphere-raster-passive.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1105-owned-base-morrowind-atmosphere-raster-passive-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.sink = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 6)
        self.assertEqual(self.verification["checks_total"], 6)
        self.assertEqual(
            self.verification["classification"],
            "atmosphere_pass0_is_fully_back_culled_at_panorama",
        )

    def test_visible_atmosphere_is_fully_back_culled(self) -> None:
        raster = self.verification["raster"]
        self.assertEqual(raster["sky_pass"], "0")
        self.assertEqual(raster["visible_triangles"], "10")
        self.assertEqual(raster["window_cw"], "10")
        self.assertEqual(raster["window_ccw"], "0")
        self.assertEqual(raster["front_facing"], "0")
        self.assertEqual(raster["culled"], "10")
        self.assertEqual(raster["raster_candidates"], "0")

    def test_ordinary_draw_changes_no_framebuffer_pixels(self) -> None:
        passive = self.verification["passive"]
        framebuffer = self.verification["framebuffer"]
        self.assertEqual(passive["ordinary_production_draw"], "1")
        self.assertEqual(passive["render_state_changed"], "0")
        self.assertEqual(passive["duplicate_draw"], "0")
        self.assertEqual(passive["clear"], "0")
        self.assertEqual(framebuffer["changed_pixels"], 0)
        self.assertEqual(framebuffer["changed_rgb_bytes"], 0)
        self.assertEqual(framebuffer["pre_sha256"], framebuffer["post_sha256"])

    def test_diagnostic_is_release_disabled_and_panorama_armed(self) -> None:
        self.assertTrue(self.stage["atmosphere_raster_candidates_enabled"])
        self.assertTrue(self.stage["atmosphere_passive_contribution_enabled"])
        self.assertTrue(self.stage["panorama_camera_armed"])
        self.assertFalse(self.stage["render_state_changed"])
        self.assertFalse(self.stage["duplicate_draw"])
        self.assertIn("wp1105-atmosphere-raster-candidates.enabled", self.sink)
        self.assertIn("wp1105-atmosphere-passive-contribution.enabled", self.backend)
        self.assertIn("wp1105_atmosphere_capture_gate_passed", self.runner)

    def test_world_content_is_not_overclaimed(self) -> None:
        panorama = self.report["panorama"]
        decision = self.report["decision"]
        self.assertTrue(panorama["production_textured_land_visible"])
        self.assertTrue(panorama["buildings_visible"])
        self.assertFalse(panorama["atmosphere_background_visible"])
        self.assertFalse(panorama["foliage_established"])
        self.assertFalse(panorama["broad_world_complete"])
        self.assertFalse(decision["world_content_loader_failure"])
        self.assertTrue(decision["atmosphere_raster_failure"])
        self.assertFalse(decision["causal_front_winding_repair_proved"])

    def test_hardware_and_product_boundaries_remain_open(self) -> None:
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])
        self.assertEqual(
            self.report["hardware"]["ordinary_single_player_start_to_visible_world"],
            "open_on_physical_ps3",
        )
        self.assertEqual(
            self.report["hardware"]["tes3mp_start_to_visible_world"],
            "open_and_deprioritized",
        )


if __name__ == "__main__":
    unittest.main()
