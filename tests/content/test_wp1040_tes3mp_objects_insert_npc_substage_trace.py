from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1040Tes3mpObjectsInsertNpcSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/"
                "wp1040-tes3mp-objects-insert-npc-substage-trace.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/"
                "wp1040-owned-goty-tes3mp-objects-insert-npc-substage-trace-rpcs3-0001/"
                "objects-insert-npc-substage-trace-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1040-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp1040-owned-goty-tes3mp-objects-insert-npc-substage-trace-rpcs3-v1/"
                "result.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_is_trace_only_over_exact_wp1039_source(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1039")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "3d81e743d2c5295c20eb9ce3355cf210bd860a3bed0d728f52d2ebaf71dd9c8d",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])
        self.assertEqual(len(self.stage["only_payload_changes_from_wp1039"]), 2)

    def test_linked_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "97da14fc084c8ab05994f40fea08b4282a9206999cab6e00ac3733f83a2d6f67",
        )
        self.assertEqual(
            target["linked_elf_sha256"],
            "efb263d096cc3cc2ae92f03af16d825ebd881b5e4901337d75ae71ea6eea0ac5",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "3cabd5880377a8de4bb3c16343407055bcac2c5a110f64c3a7b7d522b7b609ed",
        )

    def test_nested_traces_resolve_npc_animation_new_expression(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(
            trace["outer_sequence"], ["before:rendering", "exception:rendering"]
        )
        self.assertEqual(
            trace["rendering_insertion_sequence"],
            [
                "before:duplicate_guard",
                "before:corrected_model_lookup",
                "before:direct_node_rotation",
                "before:rendering_insertion",
                "exception:rendering_insertion",
            ],
        )
        self.assertEqual(
            trace["objects_insert_npc_sequence"],
            [
                "before:insert_begin",
                "before:actor_mask",
                "before:type_branch",
                "before:npc_animation_construction",
                "exception:npc_animation_construction",
            ],
        )
        self.assertEqual(
            trace["resolved_expression"],
            "new NpcAnimation(ptr, baseNode, mResourceSystem)",
        )

    def test_memory_delta_repeats_but_absolute_boundary_shifts(self) -> None:
        trace = self.report["trace"]
        comparison = self.report["memory_comparison"]
        self.assertEqual(trace["available_before_bytes"], 3645440)
        self.assertEqual(trace["available_at_exception_bytes"], 2859008)
        self.assertEqual(trace["available_delta_bytes"], -786432)
        self.assertEqual(comparison["absolute_boundary_shift_bytes"], -655360)
        self.assertEqual(comparison["wp1039_available_delta_bytes"], -786432)
        self.assertEqual(comparison["wp1040_available_delta_bytes"], -786432)

    def test_completed_and_unentered_substeps_are_explicit(self) -> None:
        trace = self.report["trace"]
        self.assertTrue(trace["insert_begin_completed"])
        self.assertTrue(trace["actor_mask_assignment_completed"])
        self.assertTrue(trace["npc_type_branch_selected"])
        self.assertFalse(trace["object_map_insertion_entered"])
        self.assertFalse(trace["inventory_listener_entered"])
        self.assertFalse(trace["container_listener_entered"])

    def test_new_expression_scope_is_not_overstated(self) -> None:
        scope = self.report["new_expression_scope"]
        self.assertFalse(scope["raw_object_allocation_identified"])
        self.assertFalse(scope["animation_base_constructor_identified"])
        self.assertFalse(scope["actor_animation_base_constructor_identified"])
        self.assertFalse(scope["npc_member_initialization_identified"])
        self.assertFalse(scope["npc_constructor_body_substep_identified"])
        self.assertIn("raw storage allocation for NpcAnimation", scope["includes"])
        self.assertIn("NpcAnimation constructor body", scope["includes"])

    def test_formal_diagnostic_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(
            self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"]
        )

    def test_overlay_and_runner_encode_all_objects_substages(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp1040-ps3-objects-insert-npc-substage-trace.patch"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/"
            "run-owned-goty-tes3mp-objects-insert-npc-substage-trace-rpcs3-wp1040.ps1"
        ).read_text(encoding="utf-8")
        for substage in (
            "insert_begin",
            "actor_mask",
            "type_branch",
            "npc_animation_construction",
            "object_map_insertion",
            "inventory_listener",
            "container_listener",
        ):
            self.assertIn(substage, overlay)
            self.assertIn(substage, runner)
        self.assertIn("OPENMW_PS3_WP1040_OBJECTS_INSERT_NPC_SUBSTAGE", overlay)

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1041")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1041")
        claims = self.report["claims"]
        self.assertTrue(
            claims[
                "tes3mp_current_image_exterior_actor_npc_animation_new_expression_failure"
            ]
        )
        self.assertFalse(
            claims[
                "tes3mp_current_image_exterior_actor_constructor_layer_identified"
            ]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
