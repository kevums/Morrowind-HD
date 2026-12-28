from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp969-terrain-blend-contract-rpcs3-0003"
PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)


class Wp969TerrainBlendContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_terrain_blend_contract_rpcs3_wp969.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_terrain_blend_contract_rpcs3_wp969.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp969-owned-goty-terrain-blend-contract-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.overlay_path = (
            ROOT / "overlays/openmw-0.51.0/wp969-ps3-terrain-blend-contract.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.bridge_header = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.resource_header = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp"
        ).read_text(encoding="utf-8")
        cls.resource = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.world_bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.render_test = (
            ROOT / "tests/renderer/test_osg_render_leaf_bridge.cpp"
        ).read_text(encoding="utf-8")
        cls.resource_test = (
            ROOT / "tests/renderer/test_osg_resource_lowering.cpp"
        ).read_text(encoding="utf-8")
        cls.formal = json.loads(
            (EVIDENCE / "terrain-blend-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp969-terrain-blend-contract.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp969-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0148-capture-exact-terrain-blend-contract.md"
        ).read_text(encoding="utf-8")

    def test_owner_stage_is_v3_hash_pinned_opt_in_and_not_hardware(self) -> None:
        for token in (
            "wp969-terrain-blend-contract-nativepack-v3/EBOOT.BIN",
            "d440131867cd6cded095d9bfc417ac63ec870b83fff5dd0b6d60441b08246d04",
            "f37576176d33286ec712d3d8c4e466c1961cc2fcd6d77169cb246da8034f1706",
            "wp968-terrain-base-opaque.enabled",
            "wp969-terrain-blend-contract.enabled",
        ):
            self.assertIn(token, self.stager)
        self.assertTrue(self.stage["terrain_blend_selected_blend_advertised"])
        self.assertFalse(self.stage["terrain_blend_selected_submission_enabled"])
        self.assertFalse(self.stage["physical_ps3_evidence"])

    def test_overlay_selects_only_first_non_base_layer_with_original_state(self) -> None:
        for token in (
            "firstBlendLayer",
            "OpenMWPS3TerrainBlendContractEnvironment",
            "wp969-terrain-blend-contract.enabled",
            "BlendFunc::value()",
            "depth=equal",
            "setTextureAttributeAndModes(1, blendmap.get())",
            'defineMap["blendMap"] = useBlendMap ? "1" : "0"',
        ):
            self.assertIn(token, self.overlay)
        self.assertEqual(self.overlay.count("diff --git "), 21)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "b967b316893a9ac3de0032e5719a45de1833f6d512121437f18c4087c237574c",
        )

    def test_resolved_contract_is_exact_and_compiled_fixture_covered(self) -> None:
        source = self.bridge_header + self.bridge
        for token in (
            "TerrainBlendContractEnvironmentStateSetName",
            "osg::BlendFunc::SRC_ALPHA",
            "osg::BlendFunc::ONE",
            "NativeBlendMode::Additive",
            "osg::Depth::EQUAL",
            "DepthCompare::Equal",
            "draw.blendMode = blendMode",
        ):
            self.assertIn(token, source)
        for token in (
            "terrain-blend-contract",
            "activeTextureUnitMask",
            "NativeBlendMode::Additive",
            "DepthCompare::Equal",
        ):
            self.assertIn(token, self.render_test)

    def test_program_telemetry_and_resource_hard_stop_are_covered(self) -> None:
        source = self.resource_header + self.resource + self.world_bridge
        for token in (
            "terrainBlendProgramRejections",
            "terrainBlendLastProgramSha256",
            "terrainBlendLastActiveTextureUnitMask",
            "terrainBlendLastBlendMode",
            "terrainBlendLastDepthCompare",
            "OPENMW_PS3_WP969_TERRAIN_BLEND_CONTRACT",
            "EnvironmentRouteCategory::TerrainBlend",
            "skip(ResourceLowerStatus::UnsupportedProgram)",
        ):
            self.assertIn(token, source)
        # WP969's hard stop is historical evidence, not a constraint on later
        # work packages that deliberately implement the reviewed program.
        self.assertIn('"resource_submitted": "0"', self.verifier)
        self.assertIn("does not add a finite terrain-blend program", self.adr)

    def test_formal_verifier_pins_exact_shader_state_and_zero_submission(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["program_sha256"], PROGRAM_SHA256)
        terrain = self.formal["terrain_blend"]
        self.assertEqual(
            (
                terrain["leaves"],
                terrain["rejected"],
                terrain["emitted"],
                terrain["program_rejected"],
                terrain["active_units"],
                terrain["blend_mode"],
                terrain["depth_compare"],
                terrain["resource_submitted"],
            ),
            ("33", "17", "16", "16", "0x0000000000000003", "3", "4", "0"),
        )
        self.assertIn("contract_exact", self.verifier)

    def test_frame_is_valid_without_claiming_correct_scenery(self) -> None:
        self.assertEqual(
            self.formal["frame"],
            {
                "width": 1280,
                "height": 720,
                "sha256": "091b2bb97e3afcdc11ab2be8ebb62607d098b2a1dab34568c6a055f33b77e4f1",
            },
        )
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertTrue(
            self.report["rpcs3"][
                "malformed_black_and_warped_exterior_geometry_observed"
            ]
        )

    def test_audit_retains_all_requirements_and_selects_wp970(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-970")
        self.assertIn("unit-1 blend map", self.audit["next_work"]["objective"])
        self.assertEqual(self.report["next_work"]["work_package"], "WP-970")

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
        self.assertFalse(hardware["wp969_hardware_package_created"])
        self.assertFalse(hardware["wp969_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)


if __name__ == "__main__":
    unittest.main()
