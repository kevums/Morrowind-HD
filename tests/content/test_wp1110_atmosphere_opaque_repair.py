from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1110AtmosphereOpaqueRepairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1110-base-morrowind-atmosphere-opaque-repair-rpcs3-0001/atmosphere-opaque-repair-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1110-atmosphere-opaque-repair.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1110-owned-base-morrowind-atmosphere-opaque-repair-rpcs3-v1/result.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 5)
        self.assertEqual(self.verification["checks_total"], 5)

    def test_early_opaque_repair_is_rejected(self) -> None:
        self.assertFalse(self.verification["early_opaque_repair_accepted"])
        self.assertEqual(
            self.verification["next_candidate"],
            "late_shader_and_raster_reassert_after_texture_binding",
        )
        self.assertFalse(self.report["decision"]["early_opaque_repair_accepted"])

    def test_panorama_is_near_black(self) -> None:
        panorama = self.verification["panorama"]
        self.assertEqual(panorama["top_left_rgb"], [0, 0, 0])
        self.assertEqual(panorama["black_pixels"], 921496)
        self.assertEqual(panorama["nonblack_pixels"], 104)
        self.assertEqual(panorama["wp1108_sky_blue_pixels"], 0)
        self.assertEqual(panorama["wp1109_blank_background_pixels"], 0)

    def test_world_route_remained_active(self) -> None:
        route = self.verification["route"]
        self.assertEqual(route["world_draws"], 469)
        self.assertEqual(route["geometry_uploads"], 226)
        self.assertGreater(route["simulation_fps_average"], 30)
        self.assertTrue(self.report["accepted_run"]["returned_to_world_after_race"])

    def test_scope_and_hardware_boundaries(self) -> None:
        self.assertEqual(self.stage["registered_content"], ["Morrowind.esm"])
        self.assertTrue(self.stage["atmosphere_opaque_repair_release_default"])
        self.assertTrue(self.stage["cloud_pass2_blend_mode_preserved"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
