from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1043Tes3mpBaseAnimSourceSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/multiplayer/wp1043-tes3mp-base-anim-source-substage-trace.json").read_text()
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1043-owned-goty-tes3mp-base-anim-source-substage-trace-rpcs3-0001/base-anim-source-substage-trace-verification.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1043-product-requirements-audit.json").read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1043-owned-goty-tes3mp-base-anim-source-substage-trace-rpcs3-v1/result.json"
            ).read_text()
        )

    def test_stage_is_trace_only_over_exact_wp1042(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1042")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "47d661fd7f541043f405f0baf075e8d1d694e14a3181895af3233dd3a23ef809",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "5aa06b3d4b80bd81a9279c0671824098d00ecaa922401b10a70c813f71640994",
        )

    def test_vfs_and_anim_source_allocation_complete_before_throw(self) -> None:
        trace = self.report["trace"]
        self.assertTrue(trace["keyframe_path_ready"])
        self.assertTrue(trace["vfs_exists"])
        self.assertTrue(trace["anim_source_allocated"])
        self.assertEqual(trace["throwing_substage"], "keyframe_get_before")
        self.assertEqual(trace["outer_exception"], "std::bad_alloc")
        self.assertFalse(trace["keyframe_get_ready"])

    def test_sequence_and_memory_boundary_are_exact(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["remote_sequence"][-2:], [
            "checkpoint:keyframe_get_before",
            "exception:keyframe_get_before",
        ])
        self.assertEqual(trace["available_before_bytes"], 4694016)
        self.assertEqual(trace["available_at_exception_bytes"], 3907584)
        self.assertEqual(trace["available_delta_bytes"], -786432)

    def test_formal_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"])

    def test_observer_is_scoped_and_behavior_preserving(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1043-ps3-base-anim-source-substage-trace.patch"
        ).read_text()
        self.assertIn("Ps3Wp1043BaseAnimSourceTraceScope", overlay)
        self.assertIn("std::uncaught_exceptions()", overlay)
        self.assertIn("sPs3Wp1042UpdateNpcBaseTraceActive", overlay)
        self.assertFalse(self.report["target_control"]["behavior_changing_deep_telemetry_active"])

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1044")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1044")
        claims = self.report["claims"]
        self.assertTrue(claims["tes3mp_current_image_exterior_actor_keyframe_manager_get_failure"])
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
