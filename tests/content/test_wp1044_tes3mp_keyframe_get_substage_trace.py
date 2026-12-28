from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1044Tes3mpKeyframeGetSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/multiplayer/wp1044-tes3mp-keyframe-get-substage-trace.json").read_text()
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1044-owned-goty-tes3mp-keyframe-get-substage-trace-rpcs3-0001/keyframe-get-substage-trace-verification.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1044-product-requirements-audit.json").read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1044-owned-goty-tes3mp-keyframe-get-substage-trace-rpcs3-v1/result.json"
            ).read_text()
        )

    def test_stage_is_trace_only_over_exact_wp1043(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1043")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "c5df5086a318e2113a10492cbc9361d02cc9d38f158e8cd76809bac6501239d4",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "64893740a99cceb31086b0dfba2126c71a03235123592c0c743615af78b665e1",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "e7ddc4d7cb8c0c2fea219cf498c06a2236595f789ab64990ed8b89c7db791fb7",
        )

    def test_allocations_and_stream_open_complete_before_parse_throw(self) -> None:
        trace = self.report["trace"]
        self.assertTrue(trace["cache_miss"])
        self.assertTrue(trace["holder_allocated"])
        self.assertTrue(trace["nif_file_allocated"])
        self.assertTrue(trace["reader_constructed"])
        self.assertTrue(trace["vfs_stream_ready"])
        self.assertEqual(trace["throwing_substage"], "reader_parse_before")
        self.assertEqual(trace["outer_exception"], "std::bad_alloc")
        self.assertFalse(trace["reader_parse_ready"])

    def test_sequence_and_memory_boundary_are_exact(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(
            trace["remote_sequence"][-2:],
            ["checkpoint:reader_parse_before", "exception:reader_parse_before"],
        )
        self.assertEqual(trace["available_before_bytes"], 4694016)
        self.assertEqual(trace["available_at_exception_bytes"], 4694016)
        self.assertEqual(trace["available_delta_bytes"], 0)

    def test_formal_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"])

    def test_observer_is_scoped_and_behavior_preserving(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1044-ps3-keyframe-get-substage-trace.patch"
        ).read_text()
        self.assertIn("Ps3Wp1044KeyframeGetTraceScope", overlay)
        self.assertIn("std::uncaught_exceptions()", overlay)
        self.assertIn('name.value().find("xbase_anim")', overlay)
        self.assertFalse(self.report["target_control"]["behavior_changing_deep_telemetry_active"])

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1045")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1045")
        claims = self.report["claims"]
        self.assertTrue(claims["tes3mp_current_image_exterior_actor_nif_reader_parse_failure"])
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
