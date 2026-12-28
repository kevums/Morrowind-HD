from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002"


class Wp981PerspectiveWorldLitCensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.header = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_perspective_worldlit_census_rpcs3_wp981.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_perspective_worldlit_census_rpcs3_wp981.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp981-owned-goty-perspective-worldlit-census-rpcs3-v2/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "perspective-worldlit-census-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (
                ROOT / "reports/content/wp981-perspective-worldlit-census.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp981-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0160-census-perspective-worldlit-geometry.md"
        ).read_text(encoding="utf-8")

    def test_sink_records_bounded_post_submit_ordinary_perspective_worldlit(self) -> None:
        for token in (
            "Wp981MaximumUniquePerspectiveWorldLitDraws = 256",
            "wp981-perspective-worldlit-census.enabled",
            "openmw_ps3_wp981_perspective_worldlit_census.txt",
            "OPENMW_PS3_WP981_PERSPECTIVE_WORLDLIT schema=1",
            "packet.program != ShaderPack::ProgramId::WorldLit",
            "draw.environmentRoute != EnvironmentRouteCategory::None",
            "std::fabs(packet.projection[15]) >= 0.00001f",
        ):
            self.assertIn(token, self.sink)
        self.assertLess(
            self.sink.index("if (!mBackend.submit(packet))"),
            self.sink.rindex("traceWp981PerspectiveWorldLitCensus("),
        )

    def test_unique_key_drops_traversal_and_preserves_phase_boundary(self) -> None:
        self.assertIn("Wp981PerspectiveWorldLitKey key = { draw.meshIdentity", self.sink)
        self.assertIn("plan.primitiveIdentity, postDoorExterior", self.sink)
        self.assertIn("if (initialCabinCount == 7)", self.sink)
        self.assertIn("candidate.postDoorExterior == key.postDoorExterior", self.sink)
        key_block = self.sink[
            self.sink.index("struct Wp981PerspectiveWorldLitKey") :
            self.sink.index("struct Wp981PerspectiveWorldLitKey") + 300
        ]
        self.assertNotIn("traversal", key_block)

    def test_deep_geometry_transform_and_render_state_are_captured(self) -> None:
        for token in (
            'writeRange(output, "object_min"',
            'writeRange(output, "view_min"',
            'writeRange(output, "clip_min"',
            'writeRange(output, "ndc_min"',
            'writeRange(output, "projection_matrix"',
            'writeRange(output, "model_view_matrix"',
            'writeRange(output, "mvp_matrix"',
            "texture_width=%d texture_height=%d",
            "depth_test=%u depth_write=%u",
            "material_shininess=0x%08x",
            "fog_start=0x%08x fog_scale=0x%08x",
        ):
            self.assertIn(token, self.sink)
        self.assertIn("wp981PerspectiveWorldLitDrawsSubmitted", self.header)
        self.assertIn("wp981PerspectiveWorldLitUniqueDraws", self.header)

    def test_runner_and_stage_are_exact_owner_only_and_observation_only(self) -> None:
        self.assertIn("'WP-981'", self.runner)
        self.assertIn("perspective-worldlit-census.txt", self.runner)
        self.assertEqual(self.stage["work_package"], "WP-981")
        self.assertEqual(self.stage["stage_files"], 381)
        self.assertEqual(
            self.stage["eboot_sha256"],
            "1e114f1d7579f340f0dc814d9a536c23db8858ce3dd8724e160359f1838858d9",
        )
        self.assertEqual(
            self.stage["linked_elf_sha256"],
            "5ec51bd7e2f1969accc19264235db56c0c4c4d391aa88af68d23323e83a52d19",
        )
        self.assertEqual(
            self.stage["payload_manifest_sha256"],
            "b04b5041e43361a4a647aaad689051666192f4ed6de0d557206288bc9631c7ea",
        )
        self.assertEqual(self.stage["perspective_worldlit_census_expected_records"], 60)
        self.assertFalse(self.stage["rendering_behavior_changed"])
        self.assertNotIn(
            "wp980-orthographic-terrain-guard.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])

    def test_formal_verifier_proves_exact_census_and_wp971_shape_identity(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["records"], 60)
        self.assertEqual(self.formal["initial_cabin_records"], 7)
        self.assertEqual(self.formal["post_door_exterior_records"], 53)
        self.assertTrue(
            self.formal["checks"]["initial_cabin_matches_wp971_stable_geometry_exact"]
        )
        self.assertIn("process- or", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_transform_totals_and_mixed_w_candidate_are_exact(self) -> None:
        self.assertEqual(self.formal["referenced_vertices"], 40203)
        self.assertEqual(self.formal["finite_clip_vertices"], 40203)
        self.assertEqual(self.formal["positive_w"], 31170)
        self.assertEqual(self.formal["negative_w"], 9033)
        self.assertEqual(self.formal["near_zero_w"], 0)
        self.assertEqual(self.formal["inside_clip"], 22731)
        self.assertEqual(self.formal["mixed_w_records"], 20)
        self.assertEqual(self.formal["initial_cabin_mixed_w_records"], 4)
        self.assertEqual(self.formal["post_door_exterior_mixed_w_records"], 16)
        self.assertEqual(self.formal["largest_ndc_extremes"][0]["ordinal"], 30)
        self.assertFalse(
            self.formal["finding"]["mixed_w_perspective_worldlit_causality_proved"]
        )

    def test_observation_does_not_repair_or_claim_malformed_frame(self) -> None:
        self.assertEqual(
            hashlib.sha256(
                (EVIDENCE / "guest-door-transition-frame.ppm").read_bytes()
            ).hexdigest(),
            "b45b350b02bf3a6e9e89fe80c2c617ad0a299a0c140ad1d3aba977d9f73553a4",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 3439)
        self.assertEqual(comparison["max_channel_delta"], 1)
        self.assertEqual(comparison["dark_mask_changed_pixels"], 0)
        self.assertTrue(self.formal["finding"]["observation_only"])
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_adr_and_physical_boundaries_select_wp982(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-982")
        self.assertEqual(self.report["rejected_iteration"]["trace_records"], 256)
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-982")
        self.assertIn("sixteen post-door", self.adr)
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
        self.assertFalse(hardware["wp981_hardware_package_created"])
        self.assertFalse(hardware["wp981_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
