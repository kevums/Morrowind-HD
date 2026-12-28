from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1036CurrentTes3mpRemoteLifecycleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1036-current-shared-image-tes3mp-remote-lifecycle.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1036-owned-goty-tes3mp-current-remote-lifecycle-rpcs3-0004/current-remote-lifecycle-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1036-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )

    def test_exact_current_target_payload_is_unchanged(self) -> None:
        shared = self.report["shared_image_control"]
        self.assertEqual(shared["wp1036_payload_changes"], [])
        self.assertFalse(shared["remote_actor_ab_sentinel_present"])
        self.assertEqual(
            shared["eboot_sha256"],
            "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3",
        )

    def test_remote_actor_initial_submission_passes(self) -> None:
        actor = self.report["remote_actor_lifecycle"]
        self.assertEqual(actor["actor_creates"], 1)
        self.assertEqual(actor["initial_draws_submitted"], 21)
        self.assertEqual(actor["initial_geometry_uploads"], 32)

    def test_transform_health_and_updated_submission_pass(self) -> None:
        actor = self.report["remote_actor_lifecycle"]
        self.assertEqual(actor["target_y"], actor["applied_y"])
        self.assertEqual(actor["health_expected"], 73.25)
        self.assertEqual(actor["health_applied"], 73.25)
        self.assertGreater(actor["interpolated_frames"], 0)
        self.assertGreater(actor["stats_updates"], 0)
        self.assertEqual(actor["updated_draws_submitted"], 21)

    def test_disconnect_removes_actor_and_reference(self) -> None:
        actor = self.report["remote_actor_lifecycle"]
        self.assertEqual(actor["disconnects"], 1)
        self.assertEqual(actor["actor_deletes"], 1)
        self.assertEqual(actor["references_after_disconnect"], 0)
        self.assertEqual(actor["tracked_after_disconnect"], 0)

    def test_rgb_frame_repeat_composes_without_aux_depth(self) -> None:
        runtime = self.report["runtime"]
        self.assertTrue(runtime["accepted_frame_repeat"])
        self.assertGreater(runtime["readback_world_region_nonblack_pixels"], 0)
        self.assertEqual(runtime["auxiliary_depth_different_pixels"], 0)
        self.assertFalse(runtime["auxiliary_depth_required_for_actor_gate"])

    def test_formal_verifier_passes_all_checks(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)

    def test_exterior_actor_rendering_remains_open(self) -> None:
        control = self.report["late_exterior_control"]
        self.assertTrue(control["actor_created"])
        self.assertTrue(control["actor_updated"])
        self.assertTrue(control["actor_removed"])
        self.assertFalse(control["actor_native_submission"])
        self.assertIn("std::bad_alloc", control["failure"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1037")

    def test_probe_and_runner_encode_current_timing_and_exterior_cells(self) -> None:
        probe = (
            ROOT / "platform/ps3/multiplayer/Tes3mpTransportProbe.cpp"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/run-owned-goty-tes3mp-current-remote-lifecycle-rpcs3-wp1036.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("bool targetCellReady = false", probe)
        self.assertIn("--stock-world-lifecycle-current-delayed", probe)
        self.assertIn("runStockWorldAnchorClient(120000, 15000, true)", probe)
        self.assertIn("--stock-world-lifecycle-current-delayed", runner)

    def test_server_and_decoder_are_preserved(self) -> None:
        runtime = self.report["runtime"]
        self.assertEqual(runtime["decoder_observed"], "Interpreter (static)")
        self.assertTrue(runtime["decoder_request_honored"])
        self.assertEqual(runtime["tes3mp_server_pid"], 5456)
        self.assertTrue(runtime["tes3mp_server_preserved"])

    def test_physical_and_sustained_claims_remain_open(self) -> None:
        claims = self.report["claims"]
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])
        self.assertFalse(self.audit["completion_claimed"])


if __name__ == "__main__":
    unittest.main()
