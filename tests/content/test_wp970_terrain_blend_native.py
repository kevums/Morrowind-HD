from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp970-terrain-blend-native-rpcs3-0001"
PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)


class Wp970TerrainBlendNativeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_terrain_blend_native_rpcs3_wp970.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_terrain_blend_native_rpcs3_wp970.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp970-owned-goty-terrain-blend-native-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.overlay_path = (
            ROOT / "overlays/openmw-0.51.0/wp970-ps3-terrain-blend-native.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.catalog = (
            ROOT / "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp"
        ).read_text(encoding="utf-8")
        cls.registry = (
            ROOT / "platform/ps3/shader_pack/ShaderPackRegistry.cpp"
        ).read_text(encoding="utf-8")
        cls.vertex = (
            ROOT / "platform/ps3/shader_pack/sources/terrain_blend.vcg"
        ).read_text(encoding="utf-8")
        cls.fragment = (
            ROOT / "platform/ps3/shader_pack/sources/terrain_blend.fcg"
        ).read_text(encoding="utf-8")
        cls.resource = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.resource_test = (
            ROOT / "tests/renderer/test_osg_resource_lowering.cpp"
        ).read_text(encoding="utf-8")
        cls.formal = json.loads(
            (EVIDENCE / "terrain-blend-native-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp970-terrain-blend-native.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp970-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0149-dedicated-native-terrain-blend-program.md"
        ).read_text(encoding="utf-8")

    def test_owner_stage_is_hash_pinned_opt_in_and_not_hardware(self) -> None:
        for token in (
            "wp970-terrain-blend-nativepack-v1/EBOOT.BIN",
            "9749fff576630f46dfba30b4405ad44c4e42578d5d1ee0254f55353051355b19",
            "a37c140d3a5db12b776ffe25fe07242cf2b62e8137dab111b4e912cdf95d8537",
            "native_submission_enabled=True",
        ):
            self.assertIn(token, self.stager)
        self.assertIn(
            "wp968-terrain-base-opaque.enabled", self.stage["enabled_sentinels"]
        )
        self.assertIn(
            "wp970-terrain-blend-native.enabled", self.stage["enabled_sentinels"]
        )
        self.assertTrue(self.stage["terrain_blend_selected_submission_enabled"])
        self.assertFalse(self.stage["physical_ps3_evidence"])

    def test_overlay_selects_only_the_reviewed_first_blend_layer(self) -> None:
        for token in (
            "ps3TerrainBlendNativeDiagnostic",
            "wp970-terrain-blend-native.enabled",
            "firstBlendLayer",
            "OpenMWPS3TerrainBlendContractEnvironment",
            "diffuse_unit=0",
            "blendmap_unit=1",
            "src=src_alpha dst=one depth=equal",
        ):
            self.assertIn(token, self.overlay)
        self.assertEqual(self.overlay.count("diff --git "), 21)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "2d8512791ca02774407fa2a1279827509b2cd49296410278c36234b14c6ff9be",
        )

    def test_finite_catalog_pins_only_the_exact_captured_hash(self) -> None:
        source = self.catalog + self.registry
        for token in (
            "ProgramId::TerrainBlend",
            '"terrain_blend"',
            PROGRAM_SHA256,
            "terrain_blend_vpo",
            "terrain_blend_fpo",
            # The finite catalog gained the separately reviewed WP-1000 sky
            # program after WP-970; terrain blend remains one exact entry.
            "std::array<Permutation, 9> Permutations",
        ):
            self.assertIn(token, source)

    def test_shader_has_distinct_two_texture_coordinates_and_blend_alpha(self) -> None:
        for token in (
            "float4x4 textureMatrix",
            "float4x4 blendTextureMatrix",
            "diffuseMapUV",
            "blendMapUV",
        ):
            self.assertIn(token, self.vertex)
        for token in (
            "sampler2D diffuseMap",
            "sampler2D blendMap",
            "tex2D(diffuseMap, diffuseMapUV)",
            "tex2D(blendMap, blendMapUV).a",
            "lighting.a * blendAlpha",
        ):
            self.assertIn(token, self.fragment)

    def test_resource_and_rsx_boundaries_revalidate_the_exact_contract(self) -> None:
        for token in (
            "draw.activeTextureUnitMask != 0x3U",
            "draw.blendTexture == nullptr",
            "DepthCompare::Equal",
            "NativeBlendMode::Additive",
            "packet.blendTexture = blendTexture",
            "packet.blendTextureMatrix = draw.blendTextureMatrix",
        ):
            self.assertIn(token, self.resource)
        for token in (
            "submitTerrainBlend",
            "GCM_SRC_ALPHA, GCM_ONE, GCM_SRC_ALPHA, GCM_ONE",
            "mTerrainBlendMapSampler",
            "packet.blendTextureMatrix.data()",
            "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE",
        ):
            self.assertIn(token, self.backend)

    def test_compiled_fixture_covers_success_and_fail_closed_mismatch(self) -> None:
        for token in (
            "TerrainBlendProgramSha",
            "ProgramId::TerrainBlend",
            "submittedBeforeTerrainBlend",
            "blendTextureMatrix",
            "UnsupportedProgram",
        ):
            self.assertIn(token, self.resource_test)

    def test_formal_verifier_proves_fifteen_exact_native_submissions(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["program_sha256"], PROGRAM_SHA256)
        contract = self.formal["blend_contract"]
        self.assertEqual(contract["accepted_resource_visits"], 15)
        self.assertEqual(contract["accepted_rsx_submissions"], 15)
        self.assertEqual(contract["bridge_rejections"], 17)
        self.assertEqual(contract["finite_mapper_rejections"], 1)
        self.assertIn("other_permutations_fail_closed", self.verifier)

    def test_frame_is_valid_without_claiming_correct_scenery(self) -> None:
        self.assertEqual(
            self.formal["frame"],
            {
                "width": 1280,
                "height": 720,
                "sha256": "766e48e5b3b2edb36011349185280484cb3fc2cf64e3afce5250833b238fb087",
                "world_region_nonblack_pixels": 552252,
            },
        )
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertTrue(
            self.report["rpcs3"][
                "malformed_black_and_warped_exterior_geometry_observed"
            ]
        )

    def test_audit_and_physical_boundaries_select_wp971(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-971")
        self.assertIn("vertex/index/transform", self.audit["next_work"]["objective"])
        self.assertEqual(self.report["next_work"]["work_package"], "WP-971")
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp970_hardware_package_created"])
        self.assertFalse(hardware["wp970_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)


if __name__ == "__main__":
    unittest.main()
