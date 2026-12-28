from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONTROL = ROOT / "reports/runtime/wp983-post-door-all-negative-w-control-rpcs3-0006"
GUARD = ROOT / "reports/runtime/wp983-post-door-all-negative-w-guard-rpcs3-0004"


class Wp983PostDoorAllNegativeWGuardTest(unittest.TestCase):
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
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp983-ps3-post-door-camera-toggle.patch"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_post_door_all_negative_w_guard_rpcs3_wp983.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_post_door_all_negative_w_guard_rpcs3_wp983.py"
        ).read_text(encoding="utf-8")
        cls.control_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp983-owned-goty-post-door-all-negative-w-control-rpcs3-v5/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.guard_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp983-owned-goty-post-door-all-negative-w-guard-rpcs3-v5/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (GUARD / "post-door-all-negative-w-guard-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp983-post-door-all-negative-w-guard.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp983-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0162-reject-post-door-all-negative-w-causality.md"
        ).read_text(encoding="utf-8")

    def test_guard_is_release_disabled_and_before_backend_submit(self) -> None:
        for token in (
            "wp983-post-door-all-negative-w-guard.enabled",
            "wp983-post-door-all-negative-w-control.enabled",
            "packet.program != ShaderPack::ProgramId::WorldLit",
            "draw.environmentRoute != EnvironmentRouteCategory::None",
            "decision.positiveW == 0",
            "decision.negativeW == decision.referenced",
        ):
            self.assertIn(token, self.sink)
        self.assertLess(
            self.sink.index("if (wp983Decision.suppress)"),
            self.sink.index("if (!mBackend.submit(packet))"),
        )

    def test_candidate_learning_retains_discovery_and_suppresses_only_repeat(self) -> None:
        self.assertIn("if (initialCabinCount == 7)", self.sink)
        self.assertIn("postDoorAllNegativeWCandidateCount == 1", self.sink)
        self.assertIn("decision.suppress = false", self.sink)
        self.assertIn("decision.candidateRepeat = armed", self.sink)
        self.assertIn("wp983PostDoorAllNegativeWDrawsSuppressed", self.header)
        self.assertIn("wp983PostDoorAllNegativeWCandidateRepeats", self.header)

    def test_two_normal_pov_cycles_have_reproducible_overlay(self) -> None:
        for token in (
            "updatePs3Wp983CameraToggleDiagnostic",
            "SDL_CONTROLLER_BUTTON_RIGHTSTICK",
            "A_TogglePOV",
            "cycle=1",
            "cycle=2",
            "openmw_ps3_wp983_camera_toggle_complete.txt",
            "complete_written=%u",
        ):
            self.assertIn(token, self.overlay)

    def test_bridge_and_runner_wait_for_and_capture_completion_marker(self) -> None:
        self.assertIn("Wp983CameraToggleCompleteMarkerPath", self.bridge)
        self.assertIn("wp983CameraToggleComplete", self.bridge)
        self.assertIn("wp983PostDoorAllNegativeWReady", self.bridge)
        self.assertIn("PostDoorAllNegativeWGuardArmedMarkerPath", self.rsx)
        self.assertIn("mDoorTransitionReadbackWaitForWp983", self.rsx)
        self.assertIn("wp983-camera-toggle-complete.txt", self.runner)

    def test_control_and_guard_stages_share_exact_cell_image(self) -> None:
        self.assertEqual(self.control_stage["work_package"], "WP-983")
        self.assertEqual(self.guard_stage["work_package"], "WP-983")
        self.assertEqual(
            self.control_stage["eboot_sha256"], self.guard_stage["eboot_sha256"]
        )
        self.assertEqual(
            self.control_stage["eboot_sha256"],
            "59522f062ac0ba8fcbbf24dea1c88e5ab38c85c17d356013e8ce2c55b43eb26d",
        )
        self.assertEqual(self.control_stage["post_door_camera_toggle_cycles"], 2)
        self.assertTrue(
            self.control_stage["post_door_readback_waits_for_camera_toggle_complete"]
        )
        self.assertFalse(self.guard_stage["physical_hardware_target"])

    def test_formal_verifier_accepts_identity_and_intervention_evidence(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        candidate = self.formal["candidate"]
        self.assertEqual(candidate["vertices"], 107)
        self.assertEqual(candidate["indices"], 372)
        self.assertEqual(candidate["positive_w"], 0)
        self.assertEqual(candidate["negative_w"], 372)
        self.assertFalse(candidate["canonical_clip_volume_intersection_possible"])
        self.assertEqual(self.formal["intervention"]["guard_suppressed"], 1)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_frame_delta_is_explicitly_rejected_as_causal(self) -> None:
        frame = self.formal["frame_comparison"]
        self.assertEqual(frame["different_pixels"], 603297)
        self.assertEqual(frame["control_presentations"], 193)
        self.assertEqual(frame["guard_presentations"], 196)
        self.assertEqual(frame["direct_clear_color_transition_pixels"], 287321)
        self.assertFalse(frame["causal_attribution_accepted"])
        self.assertFalse(
            self.formal["finding"]["all_negative_w_candidate_is_visual_contributor_proved"]
        )
        self.assertFalse(self.formal["finding"]["release_guard_adopted"])
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_audit_adr_and_hardware_boundaries_select_wp984(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-984")
        self.assertEqual(len(self.report["rejected_iterations"]), 5)
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-984")
        self.assertIn("convex hull", self.adr)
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
        self.assertFalse(hardware["wp983_hardware_package_created"])
        self.assertFalse(hardware["wp983_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
