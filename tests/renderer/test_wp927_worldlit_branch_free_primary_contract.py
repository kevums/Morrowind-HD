from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp927WorldLitBranchFreePrimaryContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.vertex = (
            ROOT
            / "platform/ps3/rsx/shaders/world_lit_branch_free_primary.vcg"
        ).read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.native = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.canonical = (
            ROOT / "platform/ps3/shader_pack/sources/world_lit.vcg"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_worldlit_branch_free_primary_rpcs3_wp927.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-worldlit-branch-free-primary-rpcs3-wp927.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_runtime_override_retains_complete_worldlit_interface(self) -> None:
        for token in (
            "float4 position : POSITION",
            "float3 normal : NORMAL",
            "float2 texcoord : TEXCOORD0",
            "float4 vertexColor : COLOR0",
            "out float4 clipPosition : POSITION",
            "out float2 diffuseMapUV : TEXCOORD0",
            "out float3 viewPositionOut : TEXCOORD1",
            "out float4 shadowCoord0 : TEXCOORD2",
            "out float4 shadowCoord1 : TEXCOORD3",
            "out float4 shadowCoord2 : TEXCOORD4",
            "out float4 lightingOut : COLOR0",
            "out float4 specularOut : COLOR1",
        ):
            self.assertIn(token, self.vertex)

    def test_all_primary_light_slots_are_literal_and_count_predicated(self) -> None:
        for index in range(1, 8):
            self.assertIn(f"lightPosition[{index}]", self.vertex)
            self.assertIn(f"lightAmbient[{index}]", self.vertex)
            self.assertIn(f"lightDiffuse[{index}]", self.vertex)
            self.assertIn(f"lightAttenuation[{index}]", self.vertex)
            self.assertIn(
                f"saturate(pointLightCount - {index}.0)", self.vertex
            )
        self.assertNotIn("for (int index", self.vertex)

    def test_directional_specular_is_retained_and_point_specular_is_explicitly_open(
        self,
    ) -> None:
        self.assertIn("lightSpecular[0].xyz", self.vertex)
        self.assertIn("specularTerm(viewNormal, viewDirection, sunDirection)", self.vertex)
        for index in range(1, 8):
            self.assertNotIn(f"lightSpecular[{index}]", self.vertex)
        self.assertIn("Point-light specular is intentionally", self.vertex)

    def test_cell_runtime_compiles_and_selects_the_override(self) -> None:
        self.assertIn(
            "shaders/world_lit_branch_free_primary.vcg "
            "world_lit_branch_free_primary.vpo "
            "world_lit_branch_free_primary_vpo",
            self.cmake,
        )
        for source in (self.native, self.device):
            self.assertIn("world_lit_branch_free_primary_vpo", source)
            self.assertNotIn("const_cast<unsigned char*>(world_lit_vpo)", source)

    def test_reflection_and_uploads_skip_only_optimized_constants(self) -> None:
        self.assertIn("allPresentAfterFirst(mLightAmbient)", self.native)
        self.assertIn("mLightSpecular[0] != nullptr", self.native)
        self.assertIn("allPresentAfterFirst(mLightAttenuation)", self.native)
        self.assertIn("if (mLightAmbient[index] != nullptr)", self.native)
        self.assertIn("if (mLightSpecular[index] != nullptr)", self.native)
        self.assertIn("if (mLightAttenuation[index] != nullptr)", self.native)
        self.assertIn("allPresentAfterFirst(mWorldLightAmbient)", self.device)
        self.assertIn("mWorldLightSpecular[0] != nullptr", self.device)
        self.assertIn("allPresentAfterFirst(mWorldLightAttenuation)", self.device)

    def test_canonical_wp120_shader_pack_source_remains_dynamic(self) -> None:
        self.assertIn("for (int index = 1; index < 8; ++index)", self.canonical)
        self.assertIn("lightSpecular[index].xyz", self.canonical)

    def test_rpc_stage_and_runner_keep_the_evidence_boundary_explicit(self) -> None:
        self.assertIn(
            '"runtime_worldlit_vertex_program": "world_lit_branch_free_primary"',
            self.stage,
        )
        self.assertIn('"point_light_specular_gate": "open"', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn(
            "$visible = $classification -eq "
            "'visible_with_worldlit_branch_free_primary'",
            self.runner,
        )
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)
        self.assertIn("point_light_specular_gate_open = $true", self.runner)


if __name__ == "__main__":
    unittest.main()
