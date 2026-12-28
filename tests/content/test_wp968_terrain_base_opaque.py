from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp968-terrain-base-opaque-rpcs3-0004"


class Wp968TerrainBaseOpaqueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager_path = (
            ROOT / "tools/stage_owned_goty_terrain_base_opaque_rpcs3_wp968.py"
        )
        cls.stager = cls.stager_path.read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_terrain_base_opaque_rpcs3_wp968.py"
        ).read_text(encoding="utf-8")
        cls.overlay_path = (
            ROOT / "overlays/openmw-0.51.0/wp968-ps3-terrain-base-opaque.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.catalog = (
            ROOT / "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp"
        ).read_text(encoding="utf-8")
        cls.registry = (
            ROOT / "platform/ps3/shader_pack/ShaderPackRegistry.cpp"
        ).read_text(encoding="utf-8")
        cls.vertex_shader = (
            ROOT / "platform/ps3/shader_pack/sources/terrain_base.vcg"
        ).read_text(encoding="utf-8")
        cls.fragment_shader = (
            ROOT / "platform/ps3/shader_pack/sources/terrain_base.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.backend_header = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp"
        ).read_text(encoding="utf-8")
        cls.capture_replay = (
            ROOT / "platform/ps3/renderer/NativeWorldCaptureReplay.cpp"
        ).read_text(encoding="utf-8")
        cls.resource = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.resource_test = (
            ROOT / "tests/renderer/test_osg_resource_lowering.cpp"
        ).read_text(encoding="utf-8")
        cls.permutation_test = (
            ROOT / "tests/renderer/test_osg_program_permutation.cpp"
        ).read_text(encoding="utf-8")
        cls.formal = json.loads(
            (EVIDENCE / "terrain-base-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp968-native-terrain-base-program.json")
            .read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp968-product-requirements-audit.json")
            .read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0147-dedicated-native-terrain-base-program.md"
        ).read_text(encoding="utf-8")

    def test_owner_only_stage_is_v4_hash_pinned_and_opt_in(self) -> None:
        for token in (
            "wp968-terrain-base-opaque-nativepack-v4/EBOOT.BIN",
            "0e98c593de1475b41aa8a960d7d41515bb776547fdd431a3d01cc11d1f350b4a",
            "bcc24c09656d102648dad25dfd8d46b641c4e5caf38630f37f604c5047012184",
            "wp968-terrain-base-opaque.enabled",
            '"terrain_base_blending_enabled": False',
            '"terrain_base_blendmap_enabled": False',
            '"terrain_blend_layers_unchanged": True',
            '"physical_ps3_evidence": False',
        ):
            self.assertIn(token, self.stager)

    def test_external_overlay_is_exact_and_preserves_blend_layers(self) -> None:
        for token in (
            "/app_home/openmw/wp968-terrain-base-opaque.enabled",
            "if (firstLayer && ps3TerrainBaseOpaqueDiagnostic)",
            "useBlendMap = false;",
            "OFF",
            "PROTECTED",
            "blend_layers_unchanged=1",
            "if (!firstLayer)",
            "BlendFunc::value()",
        ):
            self.assertIn(token, self.overlay)
        self.assertEqual(self.overlay.count("diff --git "), 21)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "e9060cf6a5ae25b116622b6cc945577739705cc8bc7556fafb1fb8b6be983520",
        )

    def test_exact_permutation_has_a_dedicated_finite_program(self) -> None:
        for token in (
            "ProgramId::TerrainBase",
            '"terrain_base"',
            "0be5581e01d72c4b36d1792ab7f8d94356ab20d9634c852a5f632fa6bbb0d180",
            "std::array<Permutation,",
        ):
            self.assertIn(token, self.catalog)
        self.assertIn("ProgramId::TerrainBase", self.permutation_test)
        self.assertFalse(self.report["captured_boundary"]["world_lit_alias_used"])

    def test_embedded_registry_and_capture_replay_are_reconciled(self) -> None:
        for token in (
            "std::array<Program,",
            "std::array<std::pair<const std::uint8_t*, std::size_t>,",
            "terrain_base_vpo",
            "terrain_base_fpo",
            "Permutations[4]",
            "ExpectedArtifactHash",
            "result.programs ==",
            "result.artifacts ==",
        ):
            self.assertIn(token, self.registry)
        self.assertIn("terrainProgram", self.capture_replay)
        self.assertIn("packet.shadowTextureCount != 0", self.capture_replay)
        marker = self.report["cell_shader_registry"]
        self.assertTrue(marker["registry_marker_passed"])
        self.assertFalse(marker["full_legacy_probe_passed"])
        self.assertEqual(marker["later_unrelated_timeout_stage"], "legacy_gl_sink")

    def test_shader_contract_matches_the_reviewed_opaque_base(self) -> None:
        for token in (
            "vertexColor.xyz",
            "diffuseLighting + ambientLighting",
            "materialEmission.xyz",
            "materialSpecular.xyz",
            "lightingOut = float4",
        ):
            self.assertIn(token, self.vertex_shader)
        for token in (
            "tex2D(diffuseMap, diffuseMapUV)",
            "diffuse.xyz * lighting.xyz",
            "lighting.a",
            "fogStart",
            "fogScale",
        ):
            self.assertIn(token, self.fragment_shader)
        self.assertNotIn("blendMap", self.fragment_shader)
        self.assertNotIn("shadow", self.fragment_shader)

    def test_backend_owns_epoch_microcode_and_revalidates_state(self) -> None:
        for token in (
            "TerrainFragmentEpoch",
            "mTerrainFragmentEpochs[mActiveWorldFragmentEpoch]",
            "patchFragmentConstant(terrainFragmentProgram",
            "(!baseLayer && !blendLayer)",
            "packet.alphaTest",
            "packet.blendMode != Renderer::NativeBlendMode::Disabled",
            "packet.shadowTextureCount != 0",
            "rsxSetBlendEnable(mContext, GCM_FALSE)",
            "OPENMW_PS3_WP968_TERRAIN_BASE_NATIVE",
        ):
            self.assertIn(token, self.backend + self.backend_header)

    def test_program_and_resource_census_is_covered_by_compiled_fixtures(self) -> None:
        for token in (
            "terrainBaseProgramRejections",
            "terrainBaseLastProgramStatus",
            "terrainBaseLastProgramSha256",
            "terrainBaseDrawsSubmitted",
        ):
            self.assertIn(token, self.resource + self.bridge)
        for token in (
            "terrain-base shader rejection retains exact status and hash",
            "terrain-base resources lower through the dedicated program",
            "terrain-base provenance reaches a native packet and submission census",
        ):
            self.assertIn(token, self.resource_test)

    def test_formal_verifier_pins_the_exact_causal_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        terrain = self.formal["terrain_base"]
        self.assertEqual(
            (
                terrain["leaves"],
                terrain["rejected"],
                terrain["emitted"],
                terrain["program_rejected"],
                terrain["resource_visited"],
                terrain["resource_submitted"],
            ),
            ("16", "0", "16", "0", "16", "16"),
        )
        self.assertEqual(
            (
                terrain["blend_leaves"],
                terrain["blend_rejected"],
                terrain["blend_submitted"],
            ),
            ("33", "33", "0"),
        )
        self.assertIn("terrain_census_exact", self.verifier)

    def test_frame_is_valid_without_claiming_correct_scenery(self) -> None:
        frame = self.formal["frame"]
        self.assertEqual((frame["width"], frame["height"]), (1280, 720))
        self.assertEqual(
            frame["sha256"],
            "8b0ffd6213279d68afe512970aea0b6cca94221e811777e20a07414f8f9954b4",
        )
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertTrue(
            self.report["rpcs3"][
                "malformed_black_and_warped_exterior_geometry_observed"
            ]
        )

    def test_audit_retains_all_requirements_and_selects_wp969(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-969")
        self.assertIn("blend-layer permutation", self.audit["next_work"]["objective"])
        self.assertEqual(self.report["next_work"]["work_package"], "WP-969")

    def test_physical_and_shared_engine_boundaries_remain_explicit(self) -> None:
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
        self.assertFalse(hardware["wp968_hardware_package_created"])
        self.assertFalse(hardware["wp968_hardware_test_requested"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)
        self.assertIn("No CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
