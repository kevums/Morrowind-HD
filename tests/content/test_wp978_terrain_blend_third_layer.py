from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp978-terrain-blend-third-layer-rpcs3-0001"


class Wp978TerrainBlendThirdLayerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay_path = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp978-ps3-terrain-blend-third-layer.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_terrain_blend_third_layer_rpcs3_wp978.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_terrain_blend_third_layer_rpcs3_wp978.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp978-owned-goty-terrain-blend-third-layer-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "terrain-blend-third-layer-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp978-terrain-blend-third-layer.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp978-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0157-complete-encountered-terrain-blend-layers.md"
        ).read_text(encoding="utf-8")

    def test_incremental_overlay_selects_only_layer_ordinal_three(self) -> None:
        for token in (
            "ps3TerrainBlendThirdLayerDiagnostic",
            "wp978-terrain-blend-third-layer.enabled",
            "thirdBlendLayer",
            "OpenMWPS3TerrainBlendContractEnvironment",
            "selected_layer=3",
            "ordinal_four_selected=0",
        ):
            self.assertIn(token, self.overlay)
        self.assertNotIn("ps3TerrainBlendFourthLayerDiagnostic", self.overlay)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "74313445b5f22b51707acc403f9f1285c61ee56ffaeb833038005de24d8c4773",
        )

    def test_native_marker_and_runner_publish_wp978(self) -> None:
        for token in (
            "wp978-terrain-blend-third-layer.enabled",
            "OPENMW_PS3_WP978_TERRAIN_BLEND_THIRD_LAYER schema=1",
            "selected_layer=3 ordinal_four_selected=0",
            "mReportedWp978TerrainBlendThirdLayer",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("'WP-978'", self.runner)

    def test_stager_is_exact_owner_only_and_hash_pinned(self) -> None:
        for token in (
            "wp978-terrain-blend-third-layer-nativepack-v1/",
            "ce726548193712e037c0f9b561299b47f097058b2b6314b3c019b08c4132f147",
            "1da506ef9d0613bd572a9707e55e07ef768fb346559a1dad6befc22c3d0c21a7",
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-978")
        self.assertEqual(self.stage["stage_files"], 380)
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.stage["physical_ps3_evidence"])

    def test_stage_selects_ordinals_one_through_three_only(self) -> None:
        self.assertEqual(self.stage["terrain_blend_selected_layers"], [1, 2, 3])
        self.assertTrue(self.stage["terrain_blend_third_layer_selected"])
        self.assertFalse(self.stage["terrain_blend_fourth_layer_selected"])
        self.assertIn(
            "wp978-terrain-blend-third-layer.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertNotIn(
            "wp977-terrain-blend-deep-census.enabled",
            self.stage["enabled_sentinels"],
        )

    def test_formal_verifier_proves_every_encountered_terrain_draw(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["terrain_base_submissions"], 16)
        self.assertEqual(self.formal["terrain_blend_leaves"], 33)
        self.assertEqual(self.formal["terrain_blend_bridge_rejections"], 0)
        self.assertEqual(self.formal["terrain_blend_program_rejections"], 0)
        self.assertEqual(self.formal["terrain_blend_submissions"], 33)
        self.assertFalse(self.formal["ordinal_four_selected"])
        self.assertIn("inspect_linked_elf", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_complete_terrain_does_not_repair_malformed_frame(self) -> None:
        self.assertEqual(
            hashlib.sha256(
                (EVIDENCE / "guest-door-transition-frame.ppm").read_bytes()
            ).hexdigest(),
            "d1f8bfcd4ed22a1b93ca9b5c598fd63d2f8a2c38e4315389a06a05601537bb54",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 3093)
        self.assertEqual(comparison["max_channel_delta"], 1)
        self.assertEqual(comparison["dark_mask_changed_pixels"], 0)
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_and_adr_return_to_camera_transform_path(self) -> None:
        selected = self.report["selected_follow_on"]
        self.assertEqual(selected["work_package"], "WP-979")
        self.assertIn("perspective camera/transform", selected["objective"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-979")
        self.assertIn("local vertices", self.audit["next_work"]["first_gate"])
        self.assertIn("does not prove correct exterior rendering", self.adr)

    def test_physical_and_session_boundaries_remain_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp978_hardware_package_created"])
        self.assertFalse(hardware["wp978_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3", self.adr)


if __name__ == "__main__":
    unittest.main()
