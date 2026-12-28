from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1046Tes3mpNiKeyframeDataReadSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1046-tes3mp-ni-keyframe-data-read-substage-trace.json"
            ).read_text()
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1046-owned-goty-tes3mp-ni-keyframe-data-read-substage-trace-rpcs3-0002/ni-keyframe-data-read-substage-trace-verification.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1046-product-requirements-audit.json").read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1046-owned-goty-tes3mp-ni-keyframe-data-read-substage-trace-rpcs3-v2/result.json"
            ).read_text()
        )

    def test_stage_is_trace_only_over_exact_wp1045(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1045")
        self.assertEqual(
            self.stage["source_result_sha256"],
            "9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb",
        )
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_image_and_overlay_are_hash_pinned(self) -> None:
        target = self.report["target_control"]
        self.assertEqual(target["linked_elf_imports"], 640)
        self.assertEqual(
            target["trace_eboot_sha256"],
            "ec9a28d38da3fc653e4460839be89b9213b3ad51818133c6a41a025ec6790f57",
        )
        self.assertEqual(
            target["overlay_sha256"],
            "5f86d1209ebabba7ad8b0d30f3aea6f6fe1fe00b0a8dc2772ec8a15cdd3e4e90",
        )

    def test_translation_key_map_read_is_exact_failure(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["declared_record_count"], 104)
        self.assertEqual(trace["throwing_record_index_zero_based"], 95)
        self.assertEqual(trace["throwing_record_type"], "NiKeyframeData")
        self.assertTrue(trace["rotation_map_read_complete"])
        self.assertTrue(trace["translation_map_allocated"])
        self.assertFalse(trace["translation_map_read_complete"])
        self.assertFalse(trace["scale_map_reached"])
        self.assertEqual(trace["throwing_substage"], "translations_read_before")
        self.assertEqual(trace["outer_exception"], "std::bad_alloc")

    def test_memory_boundary_is_exact_diagnostic_instance(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["available_before_bytes"], 106496)
        self.assertEqual(trace["available_at_exception_bytes"], 106496)
        self.assertEqual(trace["available_delta_bytes"], 0)
        self.assertEqual(self.report["trace_scope"]["substage_record_count"], 9)

    def test_formal_pass_does_not_close_render_gate(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.report["runtime"]["diagnostic_gate_passed"])
        self.assertFalse(self.report["runtime"]["exterior_actor_render_gate_passed"])
        self.assertFalse(self.report["runtime"]["visually_correct_cabin_or_exterior_claimed"])

    def test_observer_is_scoped_and_behavior_preserving(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp1046-ps3-ni-keyframe-data-read-substage-trace.patch"
        ).read_text()
        self.assertIn("Ps3Wp1046KeyframeDataReadTraceScope", overlay)
        self.assertIn("std::uncaught_exceptions()", overlay)
        self.assertIn('filename.find("xbase_anim")', overlay)
        self.assertIn("mRecordIndex == 95", overlay)
        self.assertFalse(self.report["target_control"]["behavior_changing_deep_telemetry_active"])

    def test_next_gate_and_claim_boundaries_are_explicit(self) -> None:
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1047")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1047")
        claims = self.report["claims"]
        self.assertTrue(
            claims["tes3mp_current_image_exterior_actor_translation_key_map_read_failure"]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
