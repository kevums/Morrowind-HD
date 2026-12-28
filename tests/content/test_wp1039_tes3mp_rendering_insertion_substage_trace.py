from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1039Tes3mpRenderingInsertionSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/"
                "wp1039-tes3mp-rendering-insertion-substage-trace.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/"
                "wp1039-owned-goty-tes3mp-rendering-insertion-substage-trace-rpcs3-0001/"
                "rendering-insertion-substage-trace-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1039-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp1039-owned-goty-tes3mp-rendering-insertion-substage-trace-rpcs3-v1/"
                "result.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_is_trace_only_over_exact_wp1038_source(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1038")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "278ce390c5a66659118254abf251e50e5d04f9875106ceec6242defd41f021ac",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])
        self.assertEqual(len(self.stage["only_payload_changes_from_wp1038"]), 2)

    def test_linked_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "fd466ce2e0b081c0011b55646f70cbc405ca298e06920601976bb72625fb60ce",
        )
        self.assertEqual(
            target["linked_elf_sha256"],
            "d932578fa0e42660af15afb9e7e1b73d223f07606e8fffa01eba05bbdadf079a",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "bfa7ef3dbc5ec7e42ade54fd2cc08a9ffccc04093efbf2e19e9393dac328d07e",
        )

    def test_outer_and_inner_traces_resolve_rendering_insertion(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(
            trace["outer_sequence"], ["before:rendering", "exception:rendering"]
        )
        self.assertEqual(
            trace["substage_sequence"],
            [
                "before:duplicate_guard",
                "before:corrected_model_lookup",
                "before:direct_node_rotation",
                "before:rendering_insertion",
                "exception:rendering_insertion",
            ],
        )
        self.assertEqual(trace["throwing_substage"], "rendering_insertion")
        self.assertEqual(
            trace["resolved_call"], "Npc::insertObjectRendering -> Objects::insertNPC"
        )
        self.assertEqual(trace["exception"], "std::bad_alloc")

    def test_memory_boundary_is_exact(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["total_memory_bytes"], 223346688)
        self.assertEqual(trace["available_before_bytes"], 4300800)
        self.assertEqual(trace["available_at_exception_bytes"], 3514368)
        self.assertEqual(trace["available_delta_bytes"], -786432)

    def test_blank_manual_ref_proves_nonpaged_npc_route(self) -> None:
        proof = self.report["branch_proof"]
        self.assertEqual(proof["manual_ref_initialization"], "CellRef::blank")
        self.assertEqual(proof["blank_refnum_content_file"], -1)
        self.assertFalse(proof["has_content_file"])
        self.assertFalse(proof["paged_reference_branch_selected"])
        self.assertTrue(proof["insert_object_rendering_selected"])
        self.assertIn("insertNPC(ptr)", proof["npc_route"])
        self.assertFalse(proof["objects_insert_npc_exact_substep_identified"])

    def test_actor_lifecycle_passes_while_submission_remains_absent(self) -> None:
        actor = self.report["actor"]
        self.assertTrue(actor["created"])
        self.assertTrue(actor["updated"])
        self.assertTrue(actor["removed"])
        self.assertEqual(actor["interpolated_frames"], 71)
        self.assertEqual(actor["initial_native_draws_submitted"], 0)
        self.assertEqual(actor["updated_native_draws_submitted"], 0)

    def test_formal_diagnostic_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])

    def test_overlay_and_runner_encode_all_insertion_substages(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp1039-ps3-rendering-insertion-substage-trace.patch"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/"
            "run-owned-goty-tes3mp-rendering-insertion-substage-trace-rpcs3-wp1039.ps1"
        ).read_text(encoding="utf-8")
        for substage in (
            "duplicate_guard",
            "corrected_model_lookup",
            "direct_node_rotation",
            "rendering_insertion",
            "node_rotation",
            "mechanics_registration",
            "ripple_emitter",
            "looping_particles",
            "physics_object_insertion",
            "shipwreck_collision_report",
            "lua_notification",
        ):
            self.assertIn(substage, overlay)
            self.assertIn(substage, runner)
        self.assertIn("OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE", overlay)

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1040")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1040")
        claims = self.report["claims"]
        self.assertTrue(
            claims[
                "tes3mp_current_image_exterior_actor_insert_object_rendering_failure"
            ]
        )
        self.assertFalse(
            claims[
                "tes3mp_current_image_exterior_actor_objects_insert_npc_substep_identified"
            ]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
