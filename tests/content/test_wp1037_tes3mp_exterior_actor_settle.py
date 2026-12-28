from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1037Tes3mpExteriorActorSettleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1037-tes3mp-exterior-actor-settled-memory.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1037-owned-goty-tes3mp-exterior-actor-settle-rpcs3-0001/exterior-actor-settle-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1037-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )

    def test_exact_target_is_reused_without_payload_change(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["wp1037_payload_changes"], [])
        self.assertEqual(
            target["eboot_sha256"],
            "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3",
        )

    def test_settled_peer_joins_expected_exterior(self) -> None:
        runtime = self.report["runtime"]
        self.assertEqual(runtime["anchor_delay_ms"], 165000)
        self.assertEqual(runtime["anchor_cell"], "16,4")
        self.assertTrue(runtime["server_preserved"])

    def test_network_engine_lifecycle_passes_without_submission(self) -> None:
        actor = self.report["actor"]
        self.assertTrue(actor["created"])
        self.assertTrue(actor["updated"])
        self.assertTrue(actor["removed"])
        self.assertEqual(actor["initial_native_draws_submitted"], 0)
        self.assertEqual(actor["updated_native_draws_submitted"], 0)

    def test_bad_alloc_persists_after_additional_settle(self) -> None:
        comparison = self.report["timing_comparison"]
        self.assertEqual(comparison["additional_settle_ms"], 15000)
        self.assertFalse(comparison["early_render_passed"])
        self.assertFalse(comparison["settled_render_passed"])
        self.assertEqual(self.report["actor"]["render_bad_alloc_count"], 1)

    def test_existing_memory_evidence_is_bounded(self) -> None:
        memory = self.report["memory_evidence"]
        self.assertEqual(memory["departure_cache_trim_released_bytes"], 0)
        self.assertEqual(memory["region_sound_checkpoint_available_bytes"], 6135808)
        self.assertGreater(
            memory["region_sound_reserve_bytes"],
            memory["region_sound_checkpoint_available_bytes"],
        )
        self.assertTrue(memory["native_readback_released_before_actor"])

    def test_formal_diagnostic_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 10)
        self.assertEqual(self.formal["checks_total"], 10)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])

    def test_runner_and_peer_encode_settle_control(self) -> None:
        probe = (
            ROOT / "platform/ps3/multiplayer/Tes3mpTransportProbe.cpp"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/run-owned-goty-tes3mp-exterior-actor-settle-rpcs3-wp1037.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("--stock-world-lifecycle-exterior-settled", probe)
        self.assertIn("runStockWorldAnchorClient(165000, 15000, true)", probe)
        self.assertIn("exterior_settle_question_answered", runner)

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1038")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1038")
        claims = self.report["claims"]
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
