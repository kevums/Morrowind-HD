from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp928WorldlitProductionFragmentContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.native = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.fragment = (
            ROOT / "platform/ps3/shader_pack/sources/world_lit.fcg"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_worldlit_production_fragment_rpcs3_wp928.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-worldlit-production-fragment-rpcs3-wp928.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_native_pair_is_branch_free_vertex_and_production_fragment(self) -> None:
        self.assertIn("world_lit_branch_free_primary_vpo", self.native)
        self.assertIn("const_cast<unsigned char*>(world_lit_fpo)", self.native)
        self.assertIn("selectWorldFragmentVariant(packet)", self.native)

    def test_production_fragment_retains_texture_shadow_fog_and_alpha_path(self) -> None:
        for token in (
            "tex2D(diffuseMap",
            "shadowSample(shadowTexture0",
            "clip(diffuse.a * lighting.a - threshold)",
            "effectiveLighting",
            "fogAmount",
        ):
            self.assertIn(token, self.fragment)

    def test_stage_reuses_wp907_control_without_wp910_fragment_override(self) -> None:
        self.assertIn(
            "stage_owned_goty_single_player_world_diagnostic_triangle_rpcs3_wp907",
            self.stage,
        )
        self.assertNotIn(
            "stage_owned_goty_single_player_world_diagnostic_lighting_rpcs3_wp910",
            self.stage,
        )
        self.assertIn(
            '"runtime_worldlit_vertex_program": "world_lit_branch_free_primary"',
            self.stage,
        )
        self.assertIn(
            '"runtime_worldlit_fragment_program": "world_lit"', self.stage
        )
        self.assertIn('"world_lit_fragment_shader_required": True', self.stage)
        self.assertIn('"ui_textured_fragment_required": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_runner_requires_exact_stage_image_and_visible_result(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-triangle-rpcs3-wp907.ps1", self.runner)
        self.assertIn("wp928_stage_metadata_passed", self.runner)
        self.assertIn("wp928_exact_eboot_passed", self.runner)
        self.assertIn("visible_with_worldlit_production_fragment", self.runner)
        self.assertIn("branch_free_production_replaces_dynamic_black", self.runner)
        self.assertIn("Fragment program block aborted prematurely", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)


if __name__ == "__main__":
    unittest.main()
