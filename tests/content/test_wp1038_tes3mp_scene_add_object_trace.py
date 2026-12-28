from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1038Tes3mpSceneAddObjectTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1038-tes3mp-scene-add-object-stage-trace.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/"
                "wp1038-owned-goty-tes3mp-scene-add-object-stage-trace-rpcs3-0001/"
                "scene-add-object-stage-trace-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1038-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp1038-owned-goty-tes3mp-scene-add-object-stage-trace-rpcs3-v1/"
                "result.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_is_trace_only_over_exact_wp1035_source(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1035")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "0682cc692c9e07e565cfa1873a8b4e8f601fc394aedd6ff46232433cd7227aca",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])
        self.assertEqual(len(self.stage["only_payload_changes_from_wp1035"]), 2)

    def test_linked_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "414827cf9545fb28a8288fe581ad98b4139429c88b119019b0ca332ba198fff0",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "db3cc55abb0482f51bec42b0a220f54790c47fcf75d9911b39f1234ab4814b01",
        )

    def test_ordered_trace_identifies_rendering_stage(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(
            trace["sequence"], ["before:rendering", "exception:rendering"]
        )
        self.assertEqual(trace["throwing_stage"], "rendering")
        self.assertEqual(trace["exception"], "std::bad_alloc")
        self.assertFalse(trace["physics_navigation_entered"])
        self.assertFalse(trace["scale_entered"])

    def test_memory_boundary_is_exact(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["available_before_bytes"], 4300800)
        self.assertEqual(trace["available_at_exception_bytes"], 3514368)
        self.assertEqual(trace["available_delta_bytes"], -786432)

    def test_rendering_stage_scope_is_not_overstated(self) -> None:
        scope = self.report["rendering_stage_scope"]
        self.assertTrue(scope["broad_first_add_object_overload"])
        self.assertFalse(scope["exact_substep_identified"])
        self.assertFalse(scope["native_rsx_submission_reached"])
        self.assertIn("insertObjectRendering or paged-node assignment", scope["ordered_substeps"])
        self.assertIn("Lua objectAddedToScene notification", scope["ordered_substeps"])

    def test_actor_lifecycle_passes_while_submission_remains_absent(self) -> None:
        actor = self.report["actor"]
        self.assertTrue(actor["created"])
        self.assertTrue(actor["updated"])
        self.assertTrue(actor["removed"])
        self.assertEqual(actor["initial_native_draws_submitted"], 0)
        self.assertEqual(actor["updated_native_draws_submitted"], 0)

    def test_formal_diagnostic_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 11)
        self.assertEqual(self.formal["checks_total"], 11)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])

    def test_overlay_and_runner_encode_all_three_outer_stages(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp1038-ps3-scene-add-object-stage-trace.patch"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/run-owned-goty-tes3mp-scene-add-object-trace-rpcs3-wp1038.ps1"
        ).read_text(encoding="utf-8")
        for stage in ("rendering", "physics_navigation", "scale"):
            self.assertIn(stage, overlay)
            self.assertIn(stage, runner)
        self.assertIn("OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE", overlay)

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1039")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1039")
        claims = self.report["claims"]
        self.assertTrue(
            claims["tes3mp_current_image_exterior_actor_throwing_stage_identified"]
        )
        self.assertFalse(
            claims["tes3mp_current_image_exterior_actor_render_substep_identified"]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
