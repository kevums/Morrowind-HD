from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp979-environment-transform-census-rpcs3-0003"


class Wp979EnvironmentTransformCensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_environment_transform_census_rpcs3_wp979.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_environment_transform_census_rpcs3_wp979.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp979-owned-goty-environment-transform-census-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "environment-transform-census-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp979-environment-transform-census.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp979-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0158-census-environment-camera-transforms.md"
        ).read_text(encoding="utf-8")

    def test_sink_records_bounded_post_submit_transform_census(self) -> None:
        for token in (
            "Wp979MaximumUniqueEnvironmentDraws = 256",
            "wp979-environment-transform-census.enabled",
            "openmw_ps3_wp979_environment_transform_census.txt",
            "OPENMW_PS3_WP979_ENVIRONMENT_TRANSFORM schema=1",
            "traceWp979EnvironmentTransformCensus(",
            'writeMatrix(output, "projection_matrix"',
            'writeMatrix(output, "mvp_matrix"',
        ):
            self.assertIn(token, self.sink)
        self.assertLess(
            self.sink.index("if (!mBackend.submit(packet))"),
            self.sink.rindex("traceWp979EnvironmentTransformCensus("),
        )

    def test_marker_and_runner_publish_exact_census(self) -> None:
        for token in (
            "OPENMW_PS3_WP979_ENVIRONMENT_TRANSFORM_CENSUS",
            "expected_records=104 record_limit=256",
            "diagnostic_submissions=0",
            "mReportedWp979EnvironmentTransformCensus",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("'WP-979'", self.runner)
        self.assertIn("environment-transform-census.txt", self.runner)

    def test_stage_is_exact_owner_only_and_hash_pinned(self) -> None:
        for token in (
            "wp979-environment-transform-census-nativepack-v3/",
            "5dc2eb3c33e245e779eb8ccab5369f1dccabe408e78b9aceb58c8cde43fba22d",
            "066510ac1431c78e04975bcb1097be09a4c1445ed29c4395ecf1f5b2995c2659",
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-979")
        self.assertEqual(self.stage["stage_files"], 381)
        self.assertEqual(
            self.stage["payload_manifest_sha256"],
            "e1b91d1ed423124169cd900d41d39a43c4b13b44fa65b22b0828f2c19699267e",
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_hardware_target"])

    def test_stage_selects_observation_only_final_configuration(self) -> None:
        self.assertEqual(self.stage["environment_transform_census_expected_records"], 104)
        self.assertEqual(self.stage["environment_transform_census_record_limit"], 256)
        self.assertEqual(self.stage["environment_transform_census_diagnostic_submissions"], 0)
        self.assertIn(
            "wp979-environment-transform-census.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertNotIn(
            "wp977-terrain-blend-deep-census.enabled",
            self.stage["enabled_sentinels"],
        )

    def test_formal_verifier_proves_exact_projection_groups(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["records"], 104)
        self.assertEqual(self.formal["orthographic_records"], 98)
        self.assertEqual(self.formal["orthographic_terrain_base_records"], 32)
        self.assertEqual(self.formal["orthographic_terrain_blend_records"], 66)
        self.assertEqual(self.formal["perspective_records"], 6)
        self.assertEqual(self.formal["perspective_terrain_base_records"], 6)
        self.assertEqual(self.formal["perspective_terrain_blend_records"], 0)
        self.assertTrue(self.formal["checks"]["cross_wp971_camera_identity_exact"])
        self.assertIn("inspect_linked_elf", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_all_referenced_transforms_are_finite_and_terrain_is_preserved(self) -> None:
        self.assertEqual(self.formal["referenced_vertices"], 159744)
        self.assertEqual(self.formal["finite_clip_vertices"], 159744)
        self.assertEqual(self.formal["positive_w"], 158362)
        self.assertEqual(self.formal["negative_w"], 1382)
        self.assertEqual(self.formal["near_zero_w"], 0)
        self.assertEqual(self.formal["inside_clip"], 152548)
        self.assertEqual(self.formal["terrain_base_submissions"], 16)
        self.assertEqual(self.formal["terrain_blend_submissions"], 33)
        self.assertEqual(self.formal["terrain_bridge_rejections"], 0)
        self.assertEqual(self.formal["terrain_program_rejections"], 0)

    def test_observation_does_not_repair_or_claim_malformed_frame(self) -> None:
        self.assertEqual(
            hashlib.sha256(
                (EVIDENCE / "guest-door-transition-frame.ppm").read_bytes()
            ).hexdigest(),
            "43a00ff1b1f40d3b246815becb83cddd5528840cd29b109ccfb8f0b93888df55",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 1317)
        self.assertEqual(comparison["max_channel_delta"], 1)
        self.assertEqual(comparison["dark_mask_changed_pixels"], 0)
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])
        self.assertFalse(self.formal["orthographic_environment_main_display_causality_claimed"])

    def test_report_audit_adr_and_hardware_boundaries_select_wp980(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-980")
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-980")
        self.assertIn("98 exact suppressions", self.report["selected_follow_on"]["first_gate"])
        self.assertIn("camera object identity", self.adr)
        self.assertIn("identify either orthographic group as a shadow camera", self.adr)
        hardware = self.report["hardware_boundary"]
        self.assertEqual(hardware["single_player_physical_start_to_visible_world"], "pending_wp955_v1.84")
        self.assertEqual(hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested")
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp979_hardware_package_created"])
        self.assertFalse(hardware["wp979_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
