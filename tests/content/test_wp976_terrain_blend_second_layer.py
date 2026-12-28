from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp976-terrain-blend-second-layer-rpcs3-0001"


class Wp976TerrainBlendSecondLayerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay_path = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp976-ps3-terrain-blend-second-layer.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.base_stager = (
            ROOT
            / "tools/stage_owned_goty_terrain_blend_contract_rpcs3_wp969.py"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_terrain_blend_second_layer_rpcs3_wp976.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_terrain_blend_second_layer_rpcs3_wp976.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp976-owned-goty-terrain-blend-second-layer-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "terrain-blend-second-layer-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp976-terrain-blend-second-layer.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp976-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0155-expose-second-terrain-blend-layer.md"
        ).read_text(encoding="utf-8")

    def test_incremental_overlay_selects_only_layer_ordinal_two(self) -> None:
        for token in (
            "ps3TerrainBlendSecondLayerDiagnostic",
            "wp976-terrain-blend-second-layer.enabled",
            "secondBlendLayer",
            "it == layers.begin() + 2",
            "OpenMWPS3TerrainBlendContractEnvironment",
            "deeper_layers_fail_closed=1",
        ):
            self.assertIn(token, self.overlay)
        self.assertNotIn("it == layers.begin() + 3", self.overlay)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "56f0070e577b7bb9f73e228549a121820952aa48b8d2379269f33e719537687a",
        )

    def test_native_marker_reports_exact_bounded_counts(self) -> None:
        for token in (
            "wp976-terrain-blend-second-layer.enabled",
            "OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER schema=1",
            "selected_layer=2 deeper_layers_fail_closed=1",
            "mReportedWp976TerrainBlendSecondLayer",
        ):
            self.assertIn(token, self.bridge)

    def test_stager_supports_explicit_result_purpose_without_reserved_override(self) -> None:
        self.assertIn("result_purpose: str | None = None", self.base_stager)
        self.assertIn("result_purpose=result_purpose or", self.base_stager)
        for token in (
            "wp976-terrain-blend-second-layer-nativepack-v1/",
            "1ca9337d7d6254f666972ff6dcae6e209cdab30cc29e5e6a20a1ad569f656423",
            "5a0af58b1a4b49cc91225cbc212eabd151a981a26c379de2235afdadcfc93270",
        ):
            self.assertIn(token, self.stager)

    def test_stage_is_owner_only_hash_pinned_and_emulator_only(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-976")
        self.assertEqual(self.stage["stage_files"], 379)
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        self.assertEqual(self.stage["terrain_blend_selected_layers"], [1, 2])
        self.assertTrue(self.stage["terrain_blend_deeper_layers_fail_closed"])
        self.assertIn(
            "wp976-terrain-blend-second-layer.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertNotIn(
            "wp975-terrain-blend-write-normals.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertIn("'WP-976'", self.runner)

    def test_formal_verifier_proves_exact_submission_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["terrain_base_submissions"], 16)
        self.assertEqual(self.formal["terrain_blend_leaves"], 33)
        self.assertEqual(self.formal["terrain_blend_bridge_rejections"], 2)
        self.assertEqual(self.formal["terrain_blend_program_rejections"], 0)
        self.assertEqual(self.formal["terrain_blend_submissions"], 31)
        self.assertIn("inspect_linked_elf", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_frame_changes_but_malformed_dark_mask_remains(self) -> None:
        frame_path = EVIDENCE / "guest-door-transition-frame.ppm"
        self.assertEqual(
            hashlib.sha256(frame_path.read_bytes()).hexdigest(),
            "172f645ede67cc2dbb809ca3e6d9aba3332ab9e924bfb2cf45422d07cf66c59d",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 590244)
        self.assertEqual(comparison["max_channel_delta"], 39)
        self.assertEqual(comparison["dark_mask_changed_pixels"], 0)
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_and_adr_select_observational_wp977(self) -> None:
        selected = self.report["selected_follow_on"]
        self.assertEqual(selected["work_package"], "WP-977")
        self.assertIn("two remaining", selected["objective"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-977")
        self.assertIn("exactly two unique", self.audit["next_work"]["first_gate"])
        self.assertIn("without changing submission behavior", self.adr)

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
        self.assertFalse(hardware["wp976_hardware_package_created"])
        self.assertFalse(hardware["wp976_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3", self.adr)


if __name__ == "__main__":
    unittest.main()
