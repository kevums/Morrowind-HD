from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1107AtmosphereDepthBlendAtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1107-base-morrowind-atmosphere-depth-blend-atlas-rpcs3-0001/atmosphere-depth-blend-atlas-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1107-atmosphere-depth-blend-atlas.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1107-owned-base-morrowind-atmosphere-depth-blend-atlas-rpcs3-v1/result.json").read_text(encoding="utf-8"))
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 5)
        self.assertEqual(self.verification["checks_total"], 5)

    def test_all_four_conditions_are_noops(self) -> None:
        framebuffer = self.verification["framebuffer"]
        self.assertEqual(framebuffer["changed_pixels"], 0)
        self.assertEqual(framebuffer["changed_rgb_bytes"], 0)
        self.assertEqual(set(framebuffer["condition_changed_pixels"].values()), {0})
        self.assertEqual(framebuffer["control_sha256"], framebuffer["atlas_sha256"])

    def test_depth_and_blend_are_not_sufficient_explanations(self) -> None:
        self.assertFalse(self.verification["ordinary_depth_rejection_is_sufficient_explanation"])
        self.assertFalse(self.verification["alpha_blend_is_sufficient_explanation"])
        self.assertFalse(self.report["decision"]["production_repair_selected"])

    def test_diagnostic_scope_and_state_restore(self) -> None:
        self.assertTrue(self.stage["atmosphere_depth_blend_atlas_enabled"])
        self.assertEqual(self.stage["same_packet_condition_draws"], 4)
        self.assertTrue(self.stage["source_state_restored"])
        self.assertFalse(self.stage["cloud_pass_affected"])
        self.assertFalse(self.stage["production_repair_enabled"])
        self.assertIn("wp1107-atmosphere-depth-blend-atlas.enabled", self.backend)

    def test_world_and_hardware_boundaries_remain_open(self) -> None:
        panorama = self.report["panorama"]
        self.assertTrue(panorama["production_textured_land_visible"])
        self.assertTrue(panorama["buildings_visible"])
        self.assertFalse(panorama["atmosphere_background_visible"])
        self.assertFalse(panorama["foliage_established"])
        self.assertFalse(panorama["broad_world_complete"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
