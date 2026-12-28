from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1042Tes3mpUpdateNpcBaseSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/"
                "wp1042-tes3mp-update-npc-base-substage-trace.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/"
                "wp1042-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-0001/"
                "update-npc-base-substage-trace-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1042-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp1042-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-v2/"
                "result.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_is_behavior_preserving_trace_over_exact_wp1041(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1041")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])
        self.assertEqual(self.stage["remote_scope_anchor"], "before:raw_storage_allocation")

    def test_linked_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "f0943b1cf8f3e60edcc3dfbe1603b6373d66848717fbc833b6d1dd7668645978",
        )
        self.assertEqual(
            target["linked_elf_sha256"],
            "de58d9a3acb455d0875a1411e18ea67340583ef67acc283adc9a60a9cff7be73",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "5ae46d8a19479c390c5e2c3cce20293745620d4674feb6ba8cc05b7ee855734a",
        )
        self.assertEqual(target["accepted_stage_revision"], "v2")
        self.assertTrue(target["stale_behavior_changing_v1_rejected"])

    def test_remote_scope_is_anchored_after_startup_local_player(self) -> None:
        scope = self.report["trace_scope"]
        self.assertEqual(scope["remote_raw_storage_start_count"], 1)
        self.assertEqual(scope["substage_record_count"], 16)
        self.assertIn("Startup local-player", scope["interpretation"])

    def test_skeleton_root_and_parts_complete_before_base_source(self) -> None:
        trace = self.report["trace"]
        self.assertTrue(trace["default_skeleton_path_ready"])
        self.assertTrue(trace["object_root_ready"])
        self.assertTrue(trace["parts_updated"])
        self.assertEqual(trace["throwing_substage"], "base_anim_source_before")
        self.assertEqual(
            trace["resolved_call"], "Animation::addAnimSource(base, smodel, false)"
        )
        self.assertFalse(trace["base_animation_source_ready"])
        self.assertFalse(trace["update_npc_base_completed"])

    def test_remote_sequence_is_exact_and_ends_at_single_exception(self) -> None:
        sequence = self.report["trace"]["remote_sequence"]
        self.assertEqual(sequence[0], "checkpoint:update_npc_base_begin")
        self.assertEqual(
            sequence[-2:],
            [
                "checkpoint:base_anim_source_before",
                "exception:base_anim_source_before",
            ],
        )
        self.assertIn("checkpoint:object_root_ready", sequence)
        self.assertIn("checkpoint:update_parts_ready", sequence)

    def test_memory_delta_repeats_while_absolute_boundary_shifts(self) -> None:
        trace = self.report["trace"]
        comparison = self.report["memory_comparison"]
        self.assertEqual(trace["available_before_bytes"], 4694016)
        self.assertEqual(trace["available_at_exception_bytes"], 3907584)
        self.assertEqual(trace["available_delta_bytes"], -786432)
        self.assertEqual(comparison["absolute_boundary_shift_bytes"], 2752512)
        self.assertEqual(comparison["wp1041_available_delta_bytes"], -786432)
        self.assertEqual(comparison["wp1042_available_delta_bytes"], -786432)

    def test_formal_diagnostic_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(
            self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"]
        )

    def test_overlay_and_runner_keep_deep_behavior_policy_inactive(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp1042-ps3-update-npc-base-substage-trace.patch"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/"
            "run-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-wp1042.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("sPs3Wp1042UpdateNpcBaseTraceActive = true", overlay)
        self.assertIn("behavior_changing_deep_telemetry_active = $false", runner)
        self.assertIn("remoteText", runner)
        self.assertIn("base_anim_source_before", runner)

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1043")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1043")
        claims = self.report["claims"]
        self.assertTrue(
            claims[
                "tes3mp_current_image_exterior_actor_base_animation_source_failure"
            ]
        )
        self.assertFalse(
            claims[
                "tes3mp_current_image_exterior_actor_add_anim_source_internal_substage_identified"
            ]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
