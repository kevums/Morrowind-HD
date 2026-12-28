from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp985ContributionAtlasTest(unittest.TestCase):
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
        cls.packet = (ROOT / "platform/ps3/renderer/NativeWorldBackend.hpp").read_text(
            encoding="utf-8"
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_contribution_atlas_rpcs3_wp985.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_contribution_atlas_rpcs3_wp985.py"
        ).read_text(encoding="utf-8")
        cls.forensic_verifier = (
            ROOT / "tools/verify_wp985_rejected_v1_atlas_forensics.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp985-owned-goty-contribution-atlas-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp985-contribution-atlas-rpcs3-0004/"
                "verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp985-contribution-atlas.json").read_text(
                encoding="utf-8"
            )
        )
        cls.forensics = json.loads(
            (
                ROOT
                / "reports/content/wp985-contribution-atlas-v1-forensics.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp985-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.interruption = json.loads(
            (
                ROOT
                / "reports/runtime/wp985-contribution-atlas-rpcs3-0002/"
                "interruption.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (ROOT / "docs/adr/0164-map-worldlit-source-contributions.md").read_text(
            encoding="utf-8"
        )

    def test_atlas_is_release_disabled_and_caches_after_normal_submit(self) -> None:
        for token in (
            "wp985-contribution-atlas.enabled",
            "wp985ContributionAtlasEnabled()",
            "cacheWp985ContributionAtlas(draw, geometryPlan, packet)",
            "source_submitted_first=1",
            "release_default=0",
        ):
            self.assertIn(token, self.sink)
        self.assertLess(
            self.sink.index("if (!mBackend.submit(packet))"),
            self.sink.index("cacheWp985ContributionAtlas(draw, geometryPlan, packet)"),
        )

    def test_capture_waits_for_completed_two_cycle_camera_route(self) -> None:
        self.assertIn("wp983_camera_toggle_complete", self.sink.lower())
        self.assertIn("wp985CameraToggleComplete()", self.sink)
        self.assertIn("Wp983CameraToggleCompleteMarkerPath", self.sink)
        self.assertIn("entryCount < Wp985MinimumAtlasEntries", self.sink)

    def test_capacity_is_64_and_overflow_fails_closed(self) -> None:
        self.assertIn("Wp985MaximumContributionAtlasEntries = 64", self.header)
        self.assertIn("++mWp985ContributionAtlasObservedCount", self.sink)
        self.assertIn("== mWp985ContributionAtlasEntries.size()", self.sink)
        self.assertIn("if (entryCount != observedCount)", self.sink)
        self.assertIn("entries=%u observed=%u", self.sink)
        self.assertEqual(self.stage["contribution_atlas_maximum_entries"], 64)
        self.assertTrue(self.stage["contribution_atlas_overflow_fails_closed"])

    def test_corrected_eight_by_eight_raster_row_contract(self) -> None:
        for token in (
            "Wp985AtlasColumns = 8",
            "Wp985AtlasRows = 8",
            "Wp985AtlasTileWidth = 160",
            "Wp985AtlasTileHeight = 90",
            "Wp985AtlasFrameHeight",
            "- tileY - Wp985AtlasTileHeight",
            "raster_tile_y=%u",
        ):
            self.assertIn(token, self.sink)
        self.assertEqual(self.stage["contribution_atlas_columns"], 8)
        self.assertEqual(self.stage["contribution_atlas_rows"], 8)
        self.assertEqual(self.stage["contribution_atlas_tile_height"], 90)
        self.assertEqual(
            self.stage["contribution_atlas_raster_y"],
            "frame_height_minus_viewport_y_minus_viewport_height",
        )

    def test_cpu_clips_all_six_planes_and_traces_pixel_bounds(self) -> None:
        for token in (
            "case 0: return point[0] + point[3]",
            "case 1: return point[3] - point[0]",
            "case 2: return point[1] + point[3]",
            "case 3: return point[3] - point[1]",
            "case 4: return point[2] + point[3]",
            "return point[3] - point[2]",
            "pixel_min_x=%.9g",
            "pixel_max_x=%.9g",
        ):
            self.assertIn(token, self.sink)

    def test_native_copy_reuses_source_packet_and_worldlit_reflection(self) -> None:
        self.assertIn("NativeDrawPacket atlas = mWp985ContributionAtlasEntries[ordinal].packet", self.sink)
        self.assertIn("atlas.diagnosticWorldVertexConstantFragment = true", self.sink)
        self.assertIn("atlas.diagnosticWp985ContributionAtlas = true", self.sink)
        self.assertIn("diagnosticWp985ContributionAtlas", self.packet)
        for token in (
            "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_RSX",
            "vertex_program=world_lit fragment_program=constant_magenta",
            "mvp_constant_index=%u",
            "mvp_constant_type=%u",
            "mvp_constant_count=%u",
        ):
            self.assertIn(token, self.backend)

    def test_bridge_finishes_atlas_and_readback_waits_for_ready_marker(self) -> None:
        self.assertIn("finishWp985ContributionAtlas()", self.bridge)
        self.assertIn("wp985-contribution-atlas.enabled", self.device)
        self.assertIn("openmw_ps3_wp985_contribution_atlas_ready.txt", self.device)
        self.assertIn("mDoorTransitionReadbackWaitForWp985", self.device)
        self.assertIn("wait_for_wp985=%u", self.device)
        self.assertIn("wp985DoorTransitionReadbackCaptured()", self.sink)
        self.assertIn("mWp985ContributionAtlasEpoch", self.sink)
        self.assertIn("diagnosticWp985ContributionAtlasEpoch", self.packet)
        self.assertTrue(self.stage["contribution_atlas_replays_until_door_readback"])
        self.assertTrue(self.stage["contribution_atlas_epoch_traced_end_to_end"])

    def test_stage_runner_and_verifier_are_v3_owner_only_contracts(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-985")
        self.assertEqual(self.stage["stage_files"], 382)
        self.assertEqual(
            self.stage["eboot_sha256"],
            "11f1d372e54ee814afb59bc5d554c1e23d94a4600e4c49fc47ccf1fa84472b0c",
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertTrue(self.stage["rpcs3_only"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertIn("'WP-985'", self.runner)
        self.assertIn("contribution-atlas-ready.txt", self.runner)
        self.assertIn("EVIDENCE_HASH_FILES", self.verifier)
        self.assertIn("BOUND_TOLERANCE_PIXELS = 2.0", self.verifier)
        self.assertIn("native_pixels_stay_within_cpu_homogeneous_clip_bounds", self.verifier)
        self.assertIn("bbox_contained", self.verifier)
        self.assertTrue(self.verification["passed"])
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(self.verification["metrics"]["entries"], 51)
        self.assertEqual(self.verification["metrics"]["visible_entries"], 45)
        self.assertEqual(
            self.verification["metrics"][
                "native_bboxes_contained_within_cpu_prediction"
            ],
            45,
        )
        self.assertEqual(
            self.verification["metrics"]["total_exact_magenta_pixels"], 27063
        )

    def test_v1_is_rejected_and_v2_interruption_is_not_openmw_failure(self) -> None:
        rejected = self.report["rejected_or_interrupted_iterations"]
        self.assertEqual(len(rejected), 3)
        self.assertEqual(rejected[0]["entries_retained"], 32)
        self.assertFalse(rejected[0]["accepted"])
        self.assertIn("saturated its 32-entry capacity", self.adr)
        self.assertEqual(
            self.interruption["status"], "interrupted_before_evidence_capture"
        )
        self.assertFalse(self.interruption["accepted_as_runtime_evidence"])
        self.assertFalse(self.interruption["failure_attributed_to_openmw"])
        self.assertFalse(self.interruption["rerun_started_automatically"])
        self.assertEqual(rejected[2]["exact_magenta_pixels"], 0)
        self.assertIn("one-shot atlas", rejected[2]["reason"])
        self.assertIn("redraw before readback", rejected[2]["reason"])

    def test_rejected_v1_forensics_prove_only_the_corrected_row_mapping(self) -> None:
        self.assertTrue(self.forensics["passed"])
        self.assertTrue(all(self.forensics["checks"].values()))
        self.assertFalse(self.forensics["evidence_accepted_as_complete_atlas"])
        metrics = self.forensics["metrics"]
        self.assertEqual(metrics["entries_at_capacity"], 32)
        self.assertFalse(metrics["observed_count_recorded"])
        self.assertEqual(metrics["visible_entries"], 28)
        self.assertEqual(metrics["legacy_visible_bounds_matching"], 0)
        self.assertEqual(metrics["corrected_visible_bounds_matching"], 28)
        self.assertEqual(metrics["invisible_tiles_empty"], 4)
        self.assertEqual(metrics["total_exact_magenta_pixels"], 8150)
        self.assertIn("EXPECTED_HASHES", self.forensic_verifier)
        self.assertIn("evidence_accepted_as_complete_atlas", self.forensic_verifier)
        self.assertFalse(self.forensics["finding"]["v2_native_runtime_proved"])

    def test_audit_accepts_wp985_runtime_and_keeps_hardware_gates_open(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-986")
        self.assertEqual(
            self.report["runtime_gate"]["state"],
            "accepted",
        )
        self.assertTrue(self.report["runtime_gate"]["formal_verifier_passed"])
        self.assertEqual(
            self.report["runtime_gate"]["metrics"]["visible_entries"], 45
        )
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-986")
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
        self.assertFalse(hardware["wp985_hardware_package_created"])
        self.assertFalse(hardware["wp985_hardware_test_requested"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
