from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1108AtmosphereCullShaderAtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1108-base-morrowind-atmosphere-cull-shader-atlas-rpcs3-0001/atmosphere-cull-shader-atlas-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1108-atmosphere-cull-shader-atlas.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1108-owned-base-morrowind-atmosphere-cull-shader-atlas-rpcs3-v1/result.json").read_text(encoding="utf-8"))
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1").read_text(encoding="utf-8")

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 6)
        self.assertEqual(self.verification["checks_total"], 6)

    def test_all_four_cull_disabled_conditions_render(self) -> None:
        framebuffer = self.verification["framebuffer"]
        self.assertEqual(framebuffer["changed_pixels"], 405157)
        self.assertEqual(framebuffer["changed_rgb_bytes"], 1215471)
        self.assertEqual(framebuffer["condition_changed_pixels"], {
            "constant_depth_off": 100472,
            "constant_lequal": 102160,
            "production_depth_off": 102119,
            "production_lequal": 100406,
        })

    def test_fragment_programs_write_distinct_expected_colors(self) -> None:
        colors = self.verification["framebuffer"]["condition_output_colors"]
        self.assertEqual(colors["production_lequal"], [
            {"pixels": 100406, "rgb": [117, 160, 215]},
        ])
        self.assertEqual(colors["production_depth_off"], [
            {"pixels": 102119, "rgb": [117, 160, 215]},
        ])
        self.assertEqual(colors["constant_lequal"], [
            {"pixels": 102160, "rgb": [255, 0, 255]},
        ])
        self.assertEqual(colors["constant_depth_off"], [
            {"pixels": 100472, "rgb": [255, 0, 255]},
        ])

    def test_cull_and_blend_disabled_output_boundary_is_proven(self) -> None:
        self.assertTrue(self.verification["cull_disable_is_required_for_observed_atlas_output"])
        self.assertFalse(self.verification["culling_is_sufficient_complete_repair"])
        self.assertTrue(self.verification["production_fragment_path_functional_with_blend_disabled"])
        self.assertTrue(self.verification["lequal_depth_path_functional_with_blend_disabled"])
        self.assertEqual(set(self.verification["prior_wp1107_condition_changed_pixels"].values()), {0})
        self.assertTrue(self.report["decision"]["cull_disable_is_required_for_observed_atlas_output"])
        self.assertFalse(self.report["decision"]["culling_is_sufficient_complete_repair"])
        self.assertFalse(self.report["decision"]["production_repair_selected"])

    def test_diagnostic_scope_and_runner_contract(self) -> None:
        self.assertTrue(self.stage["atmosphere_cull_shader_atlas_enabled"])
        self.assertTrue(self.stage["cull_disabled_for_atlas"])
        self.assertTrue(self.stage["production_and_constant_fragment_compared"])
        self.assertTrue(self.stage["source_state_restored"])
        self.assertFalse(self.stage["cloud_pass_affected"])
        self.assertFalse(self.stage["production_repair_enabled"])
        self.assertIn("wp1108-atmosphere-cull-shader-atlas.enabled", self.backend)
        self.assertIn("wp1108_atmosphere_cull_shader_gate_passed", self.runner)

    def test_world_and_hardware_boundaries_remain_open(self) -> None:
        panorama = self.report["panorama"]
        self.assertTrue(panorama["production_textured_land_visible"])
        self.assertTrue(panorama["buildings_visible"])
        self.assertTrue(panorama["diagnostic_atmosphere_output_visible"])
        self.assertFalse(panorama["production_atmosphere_release_enabled"])
        self.assertFalse(panorama["foliage_established"])
        self.assertFalse(panorama["broad_world_complete"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
