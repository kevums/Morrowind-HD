from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp982-post-door-mixed-w-guard-rpcs3-0005"


class Wp982PostDoorMixedWGuardTest(unittest.TestCase):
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
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_post_door_mixed_w_guard_rpcs3_wp982.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_post_door_mixed_w_guard_rpcs3_wp982.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp982-owned-goty-post-door-mixed-w-guard-rpcs3-v5/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "post-door-mixed-w-guard-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp982-post-door-mixed-w-guard.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp982-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0161-test-post-door-mixed-w-causality.md"
        ).read_text(encoding="utf-8")

    def test_guard_is_release_disabled_and_scoped_before_backend_submit(self) -> None:
        for token in (
            "wp982-post-door-mixed-w-guard.enabled",
            "openmw_ps3_wp982_post_door_mixed_w_guard.txt",
            "packet.program != ShaderPack::ProgramId::WorldLit",
            "draw.environmentRoute != EnvironmentRouteCategory::None",
            "std::fabs(packet.projection[15]) >= 0.00001f",
            "decision.positiveW != 0 && decision.negativeW != 0",
        ):
            self.assertIn(token, self.sink)
        self.assertLess(
            self.sink.index("if (wp982Decision.suppress)"),
            self.sink.index("if (!mBackend.submit(packet))"),
        )

    def test_two_phase_learning_retains_discovery_and_arms_at_candidate_16(self) -> None:
        self.assertIn("if (initialCabinCount == 7)", self.sink)
        self.assertIn("postDoorMixedWCandidateCount == 16", self.sink)
        self.assertIn("decision.suppress = false", self.sink)
        self.assertIn("armed && existing->postDoorExterior && existing->mixedW", self.sink)
        self.assertIn("wp982PostDoorMixedWDrawsSuppressed", self.header)
        self.assertIn("wp982PostDoorMixedWUniqueCandidates", self.header)

    def test_bridge_arms_readback_only_after_real_suppression(self) -> None:
        self.assertIn("resources.wp982PostDoorMixedWUniqueCandidates >= 16", self.bridge)
        self.assertIn("resources.wp982PostDoorMixedWDrawsSuppressed != 0", self.bridge)
        self.assertIn("openmw_ps3_wp982_post_door_mixed_w_guard_armed.txt", self.bridge)
        self.assertIn("PostDoorMixedWGuardArmedMarkerPath", self.rsx)
        self.assertIn("mDoorTransitionReadbackWaitForWp982", self.rsx)
        self.assertIn("wait_for_wp982=%u", self.rsx)

    def test_runner_accepts_extended_readback_config_and_captures_wp982_files(self) -> None:
        self.assertIn("'WP-982'", self.runner)
        self.assertIn("(?: wait_for_wp982=[01])?", self.runner)
        self.assertIn("post-door-mixed-w-guard.txt", self.runner)
        self.assertIn("post-door-mixed-w-guard-armed.txt", self.runner)

    def test_owner_only_stage_is_exact_and_excludes_prior_guards(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-982")
        self.assertEqual(self.stage["stage_files"], 381)
        self.assertEqual(
            self.stage["eboot_sha256"],
            "339001704676bca56980fa4774ebe596f020ffd4a9a851603bd3b90aba4f81c3",
        )
        self.assertEqual(
            self.stage["linked_elf_sha256"],
            "f6133d212cb6c100c4248f2ce1fddce5830cc8644b127342ebc4d3786da9c8d2",
        )
        self.assertEqual(
            self.stage["payload_manifest_sha256"],
            "d6a22a730432f0f0e40f3f85d8ecef66988751d60596fa9290f12201e019c9e5",
        )
        self.assertEqual(
            self.stage["post_door_mixed_w_guard_arms_after_unique_candidates"], 16
        )
        self.assertTrue(
            self.stage["post_door_readback_waits_for_guard_armed_marker"]
        )
        self.assertNotIn(
            "wp981-perspective-worldlit-census.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertFalse(self.stage["physical_hardware_target"])

    def test_formal_verifier_accepts_exact_candidate_and_suppression_evidence(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["unique_records"], 61)
        self.assertEqual(self.formal["initial_cabin_records"], 7)
        self.assertEqual(self.formal["unique_candidates"], 16)
        self.assertEqual(self.formal["suppressed_repeat_submissions"], 11)
        self.assertEqual(self.formal["arm_unique_ordinal"], 30)
        self.assertTrue(self.formal["candidate_shape_signature_match"])
        self.assertEqual(self.formal["exact_candidate_w_signature_overlap"], 15)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_legacy_wrapper_failure_is_transparently_bounded(self) -> None:
        legacy = self.formal["legacy_wrapper"]
        self.assertFalse(legacy["passed"])
        self.assertEqual(
            legacy["only_failed_parsed_field"],
            "wp961_door_readback_config_enabled",
        )
        self.assertEqual(legacy["observed_extended_config"]["wait_for_wp982"], "1")
        self.assertIn("legacy_wrapper_mismatch", self.verifier)

    def test_frame_ab_proves_contribution_not_root_cause_or_repair(self) -> None:
        self.assertEqual(
            hashlib.sha256(
                (EVIDENCE / "guest-door-transition-frame.ppm").read_bytes()
            ).hexdigest(),
            "808022387378952404d7b8ef4b14d4f52528d4e0458d4d2058ccbd512e25e163",
        )
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["different_pixels"], 327880)
        self.assertEqual(comparison["different_world_pixels"], 286588)
        finding = self.formal["finding"]
        self.assertTrue(finding["mixed_w_perspective_worldlit_causality_proved"])
        self.assertFalse(finding["candidate_is_root_cause"])
        self.assertFalse(finding["malformed_exterior_repaired"])
        self.assertFalse(finding["release_guard_adopted"])
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_adr_and_hardware_boundaries_select_wp983(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-983")
        self.assertEqual(len(self.report["rejected_iterations"]), 4)
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-983")
        self.assertIn("causal contributor", self.adr)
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
        self.assertFalse(hardware["wp982_hardware_package_created"])
        self.assertFalse(hardware["wp982_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
