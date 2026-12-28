from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp980-orthographic-terrain-guard-rpcs3-0001"


class Wp980OrthographicTerrainGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.header = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp").read_text(
            encoding="utf-8"
        )
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_orthographic_terrain_guard_rpcs3_wp980.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_orthographic_terrain_guard_rpcs3_wp980.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp980-owned-goty-orthographic-terrain-guard-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "orthographic-terrain-guard-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp980-orthographic-terrain-guard.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp980-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0159-disprove-orthographic-terrain-causality.md"
        ).read_text(encoding="utf-8")

    def test_guard_is_bounded_release_disabled_and_pre_submit(self) -> None:
        for token in (
            "Wp980MaximumUniqueTerrainDecisions = 256",
            "wp980-orthographic-terrain-guard.enabled",
            "openmw_ps3_wp980_orthographic_terrain_guard.txt",
            "OPENMW_PS3_WP980_ORTHOGRAPHIC_TERRAIN_GUARD schema=1",
            "traceWp980OrthographicTerrainDecision(",
        ):
            self.assertIn(token, self.sink)
        guard = self.sink.index("if (wp980TerrainGuard && !wp980Perspective)")
        submit = self.sink.index("if (!mBackend.submit(packet))", guard)
        self.assertLess(guard, submit)

    def test_guard_scope_retains_perspective_and_worldlit(self) -> None:
        self.assertIn("std::fabs(packet.projection[15]) < 0.00001f", self.sink)
        self.assertIn("if (wp980TerrainGuard && wp980Perspective)", self.sink)
        self.assertIn("++mStats.wp980PerspectiveTerrainDrawsSubmitted", self.sink)
        self.assertIn("ordinary_worldlit_unchanged", self.stager)
        self.assertNotIn("EnvironmentRouteCategory::WorldLit);\n        if (wp980TerrainGuard", self.sink)

    def test_stats_summary_and_runner_are_wired(self) -> None:
        for token in (
            "wp980OrthographicTerrainDrawsSuppressed",
            "wp980PerspectiveTerrainDrawsSubmitted",
        ):
            self.assertIn(token, self.header)
        for token in (
            "OPENMW_PS3_WP980_ORTHOGRAPHIC_TERRAIN_GUARD_SUMMARY",
            "expected_unique=104 expected_suppressed=98",
            "mReportedWp980OrthographicTerrainGuard",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("'WP-980'", self.runner)
        self.assertIn("orthographic-terrain-guard.txt", self.runner)

    def test_stage_is_exact_owner_only_and_hash_pinned(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-980")
        self.assertEqual(self.stage["stage_files"], 381)
        self.assertEqual(
            self.stage["eboot_sha256"],
            "adf76e2f5e7338e92e2951a9b20fc085e302fab44d15b6e7b0eb4c168728b324",
        )
        self.assertEqual(
            self.stage["linked_elf_sha256"],
            "0199c6a7d3b3a556d9b7770a89d8bfaf64a227d0ae3fdc21e653d20c8210e32b",
        )
        self.assertEqual(
            self.stage["payload_manifest_sha256"],
            "ff6735876fed6d9b339b534e30fe07c881f1f4a13ef93cd953529aefc48a09e9",
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertNotIn(
            "wp979-environment-transform-census.enabled",
            self.stage["enabled_sentinels"],
        )

    def test_formal_verifier_proves_exact_guard_and_candidate_identity(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["records"], 104)
        self.assertEqual(self.formal["orthographic_suppressions"], 98)
        self.assertEqual(self.formal["orthographic_terrain_base_suppressions"], 32)
        self.assertEqual(self.formal["orthographic_terrain_blend_suppressions"], 66)
        self.assertEqual(self.formal["perspective_retentions"], 6)
        self.assertEqual(self.formal["baseline_matrix_hash_matches"], 101)
        self.assertEqual(
            self.formal["baseline_matrix_hash_mismatch_ordinals"], [102, 103, 104]
        )
        self.assertIn("process-local addresses", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_independent_frame_disproves_candidate_without_claiming_repair(self) -> None:
        self.assertEqual(
            hashlib.sha256(
                (EVIDENCE / "guest-door-transition-frame.ppm").read_bytes()
            ).hexdigest(),
            "f119747732c29fb34ca4eefb3c039379d9e4a64c92f5abbb4f11457dff9be913",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 1332)
        self.assertEqual(comparison["max_channel_delta"], 1)
        self.assertEqual(comparison["dark_mask_changed_pixels"], 0)
        self.assertTrue(self.formal["finding"]["candidate_disproved"])
        self.assertFalse(
            self.formal["finding"][
                "orthographic_terrain_passes_cause_malformed_silhouette"
            ]
        )
        self.assertFalse(self.formal["finding"]["production_suppression_adopted"])
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_and_adr_select_observation_only_wp981(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-981")
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-981")
        self.assertFalse(self.audit["next_work"]["behavior_change"])
        self.assertIn("do not cause", self.adr)
        self.assertIn("observation-only census", self.adr)

    def test_physical_gates_remain_independent_and_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested"
        )
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp980_hardware_package_created"])
        self.assertFalse(hardware["wp980_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
