from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp975-terrain-blend-write-normals-rpcs3-0001"
ALIAS_HASH = "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"


class Wp975TerrainBlendWriteNormalsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = (
            ROOT / "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.material = (
            ROOT / "upstream/openmw/components/terrain/material.cpp"
        ).read_text(encoding="utf-8")
        cls.fragment = (
            ROOT / "upstream/openmw/files/shaders/compatibility/terrain.frag"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_terrain_blend_write_normals_rpcs3_wp975.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_terrain_blend_write_normals_rpcs3_wp975.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp975-owned-goty-terrain-blend-write-normals-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "terrain-blend-write-normals-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp975-terrain-blend-write-normals.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp975-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0154-map-terrain-blend-write-normals-color-path.md"
        ).read_text(encoding="utf-8")

    def test_exact_hash_maps_only_to_reviewed_terrain_blend_program(self) -> None:
        self.assertIn('PermutationAliases = { {', self.catalog)
        self.assertIn('ProgramId::TerrainBlend, "terrain_blend_write_normals"', self.catalog)
        self.assertIn(ALIAS_HASH, self.catalog)
        self.assertIn(ALIAS_HASH, self.bridge)

    def test_static_source_proves_color_path_equivalence_boundary(self) -> None:
        self.assertIn(
            'defineMap["writeNormals"] = (it == layers.end() - 1) ? "1" : "0";',
            self.material,
        )
        self.assertIn("#if !@disableNormals && @writeNormals", self.fragment)
        self.assertIn("gl_FragData[1].xyz = viewNormal * 0.5 + 0.5;", self.fragment)
        self.assertIn("gl_FragData[0] = applyFogAtDist", self.fragment)
        self.assertFalse(self.report["implementation"]["normal_mrt_published"])

    def test_stage_is_owner_only_hash_pinned_and_release_disabled(self) -> None:
        for token in (
            "wp975-terrain-blend-write-normals-nativepack-v1/EBOOT.BIN",
            "a0b2c39701eea25aa4f8647148a409de30f2d356470eddc9c6db645650f5b490",
            "44f61a8dc41ef95f6d7c05c3d797c1116030d6b2e63073dce80b33670b9d15a1",
            ALIAS_HASH,
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-975")
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        self.assertFalse(self.stage["terrain_blend_write_normals_release_default"])
        self.assertIn("wp975-terrain-blend-write-normals.enabled", self.stage["enabled_sentinels"])
        for prohibited in (
            "wp971-ordinary-geometry-boundary.enabled",
            "wp972-camera-pass-surface.enabled",
            "wp973-unmatched-orthographic-worldlit-guard.enabled",
            "wp974-terrain-blend-rejection-census.enabled",
        ):
            self.assertNotIn(prohibited, self.stage["enabled_sentinels"])
        self.assertIn("'WP-975'", self.runner)

    def test_formal_verifier_proves_exact_submission_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["terrain_base_submissions"], 16)
        self.assertEqual(self.formal["terrain_blend_leaves"], 33)
        self.assertEqual(self.formal["terrain_blend_bridge_rejections"], 17)
        self.assertEqual(self.formal["terrain_blend_program_rejections"], 0)
        self.assertEqual(self.formal["terrain_blend_submissions"], 16)
        self.assertIn("inspect_linked_elf", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_independent_frame_is_hash_pinned_and_change_is_visually_negative(self) -> None:
        frame_path = EVIDENCE / "guest-door-transition-frame.ppm"
        self.assertEqual(
            hashlib.sha256(frame_path.read_bytes()).hexdigest(),
            "d3266f6d43ab4956a50857ade9f38d48d888f344a96c11d185b60c0f14ce86c5",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 438)
        self.assertEqual(comparison["max_channel_delta"], 1)
        self.assertEqual(comparison["dark_mask_changed_pixels"], 0)
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_and_adr_select_only_second_blend_layer(self) -> None:
        selected = self.report["selected_follow_on"]
        self.assertEqual(selected["work_package"], "WP-976")
        self.assertIn("layer ordinal two", selected["objective"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-976")
        self.assertIn("thirty-one", self.audit["next_work"]["first_gate"])
        self.assertIn("layer ordinal two", self.adr)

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
        self.assertFalse(hardware["wp975_hardware_package_created"])
        self.assertFalse(hardware["wp975_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3", self.adr)


if __name__ == "__main__":
    unittest.main()
