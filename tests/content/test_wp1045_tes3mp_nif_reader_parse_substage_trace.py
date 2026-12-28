from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1045Tes3mpNifReaderParseSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/multiplayer/wp1045-tes3mp-nif-reader-parse-substage-trace.json").read_text()
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1045-owned-goty-tes3mp-nif-reader-parse-substage-trace-rpcs3-0001/nif-reader-parse-substage-trace-verification.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1045-product-requirements-audit.json").read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1045-owned-goty-tes3mp-nif-reader-parse-substage-trace-rpcs3-v1/result.json"
            ).read_text()
        )

    def test_stage_is_trace_only_over_exact_wp1044(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1044")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "c9154bd24357e2ef4f80bf0a7aef035f81001ef1d153c44f85b21ded73730fdb",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "f5a55691061c701a50aacc4b1dfa075bc9d7c3dc43d3954b785b1f8170238684",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "ed8d215eb5016e55a7243666457aa80997244fa059e8ab9d9c075206f6d6f881",
        )

    def test_final_keyframe_data_record_is_exact_failure(self) -> None:
        trace = self.report["trace"]
        self.assertTrue(trace["parse_prelude_complete"])
        self.assertEqual(trace["declared_record_count"], 104)
        self.assertEqual(trace["records_read_complete"], 103)
        self.assertEqual(trace["throwing_record_index_zero_based"], 103)
        self.assertEqual(trace["throwing_record_type"], "NiKeyframeData")
        self.assertEqual(trace["throwing_substage"], "record_read_before")
        self.assertEqual(trace["outer_exception"], "std::bad_alloc")

    def test_prior_keyframe_data_records_and_memory_boundary_are_exact(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["record_type_counts"]["NiKeyframeData"], 34)
        self.assertEqual(trace["ni_keyframe_data_records_read_complete"], 33)
        self.assertEqual(trace["available_before_bytes"], 368640)
        self.assertEqual(trace["available_at_exception_bytes"], 237568)
        self.assertEqual(trace["available_delta_bytes"], -131072)

    def test_formal_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"])

    def test_observer_is_scoped_and_behavior_preserving(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1045-ps3-nif-reader-parse-substage-trace.patch"
        ).read_text()
        self.assertIn("Ps3Wp1045NifParseTraceScope", overlay)
        self.assertIn("std::uncaught_exceptions()", overlay)
        self.assertIn('mFilename.find("xbase_anim")', overlay)
        self.assertFalse(self.report["target_control"]["behavior_changing_deep_telemetry_active"])

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1046")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1046")
        claims = self.report["claims"]
        self.assertTrue(claims["tes3mp_current_image_exterior_actor_ni_keyframe_data_read_failure"])
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
