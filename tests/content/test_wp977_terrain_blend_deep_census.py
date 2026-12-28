from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp977-terrain-blend-deep-census-rpcs3-0001"
PROGRAM_HASH = "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"


def records(text: str, marker: str) -> list[dict[str, str]]:
    return [
        dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line))
        for line in text.splitlines()
        if line.startswith(marker + " ")
    ]


class Wp977TerrainBlendDeepCensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay_path = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp977-ps3-terrain-blend-deep-census.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.bridge_header = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.world_bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.host_test = (
            ROOT / "tests/renderer/test_osg_render_leaf_bridge.cpp"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_terrain_blend_deep_census_rpcs3_wp977.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp977-owned-goty-terrain-blend-deep-census-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.trace_path = EVIDENCE / "terrain-blend-deep-census.txt"
        cls.trace = cls.trace_path.read_text(encoding="utf-8")
        cls.rejections = records(
            cls.trace, "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_REJECTION"
        )
        cls.formal = json.loads(
            (EVIDENCE / "terrain-blend-deep-census-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp977-terrain-blend-deep-census.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp977-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0156-census-final-terrain-blend-ordinals.md"
        ).read_text(encoding="utf-8")

    def test_overlay_labels_third_and_fourth_layers_without_selecting_them(self) -> None:
        for token in (
            "wp977-terrain-blend-deep-census.enabled",
            "thirdBlendLayer",
            "fourthBlendLayer",
            "OpenMWPS3TerrainBlendEnvironmentLayer3",
            "OpenMWPS3TerrainBlendEnvironmentLayer4",
            "selected_layers=none",
            "submissions_unchanged=1",
        ):
            self.assertIn(token, self.overlay)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "a9f899b8868fda4df7d43dc3c6b6e2a78c21c20dd4f5d50feb9e594c86beead1",
        )

    def test_bridge_preserves_deep_layer_terrain_provenance_and_rejection(self) -> None:
        source = self.bridge_header + self.bridge + self.host_test
        for token in (
            "TerrainBlendThirdLayerEnvironmentStateSetName",
            "TerrainBlendFourthLayerEnvironmentStateSetName",
            "resolvedTerrainBlendDeepLayerOrdinal",
            "traceWp977TerrainBlendDeepRejection",
            "RejectReason::BlendingEnabled",
            "terrainBlendLeavesRejected == 1",
            "terrainBlendDrawsEmitted == 0",
        ):
            self.assertIn(token, source)
        self.assertIn("OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_CENSUS", self.world_bridge)

    def test_runner_captures_durable_census_and_stage_is_exact(self) -> None:
        for token in (
            "openmw_ps3_wp977_terrain_blend_deep_census.txt",
            "terrain-blend-deep-census.txt",
            "'WP-977'",
        ):
            self.assertIn(token, self.runner)
        self.assertEqual(self.stage["work_package"], "WP-977")
        self.assertEqual(self.stage["stage_files"], 380)
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        self.assertEqual(self.stage["terrain_blend_selected_layers"], [1, 2])
        self.assertEqual(self.stage["terrain_blend_deep_census_expected_records"], 2)
        self.assertEqual(
            self.stage["terrain_blend_deep_census_diagnostic_submissions"], 0
        )

    def test_exact_two_records_are_distinct_ordinal_three_draws(self) -> None:
        self.assertEqual(len(self.rejections), 2)
        self.assertEqual([record["ordinal"] for record in self.rejections], ["1", "2"])
        self.assertEqual([record["layer_ordinal"] for record in self.rejections], ["3", "3"])
        self.assertEqual(len({record["mesh"] for record in self.rejections}), 2)
        self.assertEqual(len({record["texture1"] for record in self.rejections}), 2)
        self.assertEqual(len({record["texture0"] for record in self.rejections}), 1)
        self.assertTrue(all(record["submitted"] == "0" for record in self.rejections))

    def test_both_records_use_exact_mapped_write_normals_contract(self) -> None:
        for record in self.rejections:
            self.assertEqual(record["program_status"], "0")
            self.assertEqual(record["program_sha256"], PROGRAM_HASH)
            self.assertEqual(record["selected_id"], "7")
            self.assertEqual(record["selected_name"], "terrain_blend")
            self.assertEqual(record["active_units"], "0x3")
            self.assertEqual((record["texture0_width"], record["texture0_height"]), ("256", "256"))
            self.assertEqual((record["texture1_width"], record["texture1_height"]), ("10", "10"))

    def test_formal_verifier_preserves_submission_and_frame_boundaries(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["deep_layer_ordinals"], [3, 3])
        self.assertEqual(self.formal["diagnostic_submissions"], 0)
        self.assertEqual(self.formal["terrain_base_submissions"], 16)
        self.assertEqual(self.formal["terrain_blend_bridge_rejections"], 2)
        self.assertEqual(self.formal["terrain_blend_submissions"], 31)
        self.assertEqual(self.formal["frame_comparison"]["different_pixels"], 1854)
        self.assertEqual(self.formal["frame_comparison"]["max_channel_delta"], 1)
        self.assertEqual(self.formal["frame_comparison"]["dark_mask_changed_pixels"], 0)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_report_audit_and_adr_select_only_ordinal_three(self) -> None:
        selected = self.report["selected_follow_on"]
        self.assertEqual(selected["work_package"], "WP-978")
        self.assertIn("ordinal three", selected["objective"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-978")
        self.assertIn("thirty-three", self.audit["next_work"]["first_gate"])
        self.assertIn("no ordinal-four record", self.adr)

    def test_physical_and_correct_rendering_boundaries_remain_open(self) -> None:
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp977_hardware_package_created"])
        self.assertFalse(hardware["wp977_hardware_test_requested"])
        self.assertIn("RPCS3", self.adr)


if __name__ == "__main__":
    unittest.main()
