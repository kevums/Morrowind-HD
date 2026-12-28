from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1041Tes3mpNpcAnimationConstructionLayerTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/"
                "wp1041-tes3mp-npc-animation-construction-layer-trace.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/"
                "wp1041-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-0003/"
                "npc-animation-construction-layer-trace-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1041-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp1041-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-v2/"
                "result.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_is_trace_only_over_exact_wp1040_source(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1040")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "6c65d1b86462fae5aa9b57300e6e9c6c2ed42c5755e7cd596b99ba382daa71a5",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertTrue(self.stage["placement_construction_only_when_trace_enabled"])
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_linked_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "c826c935727ceaf3ae668b75f3e4dd26a08db92867aa926a66711765f929ecf8",
        )
        self.assertEqual(
            target["linked_elf_sha256"],
            "44aadb14dcdc5a0954d209487d49514d5f7c7ed9acd20ab4b58473a5ae4fcdb5",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "b63e1acb68795771ac4e6087895fa6894ab160f748f3d95cfb25b9264a6de509",
        )

    def test_remote_scope_is_unique_and_does_not_hide_startup_records(self) -> None:
        scope = self.report["trace_scope"]
        self.assertEqual(scope["unscoped_record_count"], 83)
        self.assertEqual(scope["startup_local_player_records"], 60)
        self.assertEqual(scope["remote_raw_storage_start_count"], 1)
        self.assertEqual(scope["remote_scope_record_count"], 23)
        self.assertIn("local player", scope["interpretation"])

    def test_raw_storage_and_bases_complete_before_update_npc_base(self) -> None:
        trace = self.report["trace"]
        self.assertTrue(trace["raw_storage_allocation_completed"])
        self.assertTrue(trace["animation_base_completed"])
        self.assertTrue(trace["actor_animation_base_completed"])
        self.assertTrue(trace["npc_member_initialization_completed"])
        self.assertTrue(trace["npc_constructor_body_entered"])
        self.assertEqual(trace["throwing_layer"], "update_npc_base")
        self.assertFalse(trace["npc_animation_completed"])
        self.assertFalse(trace["placement_construction_returned"])

    def test_remote_sequence_is_exact_and_ends_at_the_single_exception(self) -> None:
        sequence = self.report["trace"]["remote_sequence"]
        self.assertEqual(sequence[:3], [
            "before:raw_storage_allocation",
            "after:raw_storage_allocation",
            "before:placement_construction",
        ])
        self.assertIn("complete:animation_base", sequence)
        self.assertIn("complete:actor_animation_base", sequence)
        self.assertEqual(sequence[-2:], [
            "before:update_npc_base",
            "exception:update_npc_base",
        ])

    def test_memory_delta_repeats_but_absolute_boundary_shifts(self) -> None:
        trace = self.report["trace"]
        comparison = self.report["memory_comparison"]
        self.assertEqual(trace["available_before_bytes"], 1941504)
        self.assertEqual(trace["available_at_exception_bytes"], 1155072)
        self.assertEqual(trace["available_delta_bytes"], -786432)
        self.assertEqual(comparison["absolute_boundary_shift_bytes"], -1703936)
        self.assertEqual(comparison["wp1040_available_delta_bytes"], -786432)
        self.assertEqual(comparison["wp1041_available_delta_bytes"], -786432)

    def test_formal_diagnostic_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(
            self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"]
        )

    def test_overlay_and_runner_encode_the_remote_scope_and_layers(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp1041-ps3-npc-animation-construction-layer-trace.patch"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/"
            "run-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-wp1041.ps1"
        ).read_text(encoding="utf-8")
        for layer in (
            "raw_storage_allocation",
            "animation_member_initialization",
            "actor_member_initialization",
            "npc_member_initialization",
            "update_npc_base",
        ):
            self.assertIn(layer, overlay)
            self.assertIn(layer, runner)
        self.assertIn("remoteConstructionStarts", runner)

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1042")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1042")
        claims = self.report["claims"]
        self.assertTrue(
            claims["tes3mp_current_image_exterior_actor_update_npc_base_failure"]
        )
        self.assertFalse(
            claims[
                "tes3mp_current_image_exterior_actor_update_npc_base_substage_identified"
            ]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
