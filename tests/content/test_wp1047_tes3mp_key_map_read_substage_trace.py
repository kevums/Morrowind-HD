from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1047Tes3mpKeyMapReadSubstageTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1047-tes3mp-key-map-read-substage-trace.json"
            ).read_text()
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1047-owned-goty-tes3mp-key-map-read-substage-trace-rpcs3-0004/result.json"
            ).read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1047-owned-goty-tes3mp-key-map-read-substage-trace-rpcs3-v2/result.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1047-product-requirements-audit.json").read_text()
        )

    def test_formal_verifier_pins_accepted_evidence(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 12)
        self.assertEqual(self.report["checks_total"], 12)
        self.assertEqual(
            self.report["result_sha256"],
            "1d9f7e258f019bfcfe27e66652c42fe6a5a7e3d58576a6d3df134c2bf84ab9ec",
        )
        self.assertEqual(
            self.report["tty_sha256"],
            "5fecde8d0f67f812e8980e2ddfcb4b53ac6796e2195dd268d70a4e797fd6439e",
        )

    def test_stage_is_trace_only_over_wp1046(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1046")
        self.assertTrue(self.stage["diagnostic_trace_only"])
        self.assertFalse(self.stage["production_behavior_changed"])
        self.assertEqual(self.stage["stage_files"], self.stage["source_files"] + 1)
        self.assertEqual(
            self.stage["only_payload_changes_from_wp1046"],
            [
                "replace USRDIR/EBOOT.BIN with the trace-only WP1047 image",
                "add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled",
            ],
        )

    def test_rotation_reserve_is_exact_failure_boundary(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["trace_record_count"], 188)
        self.assertEqual(trace["scope_count"], 24)
        self.assertEqual(trace["complete_scope_count"], 23)
        self.assertEqual(trace["incomplete_scope_count"], 1)
        self.assertEqual(trace["throwing_scope"], 24)
        self.assertEqual(trace["throwing_map"], "rotations")
        self.assertEqual(trace["throwing_substage"], "reserve_before")
        self.assertEqual(trace["key_count"], 4994)
        self.assertEqual(trace["interpolation"], 1)
        self.assertEqual(trace["outer_exception"], "std::bad_alloc")

    def test_nominal_headroom_is_exact_diagnostic_instance(self) -> None:
        trace = self.report["trace"]
        self.assertEqual(trace["element_bytes"], 40)
        self.assertEqual(trace["requested_element_bytes"], 4994 * 40)
        self.assertEqual(trace["available_before_bytes"], 237568)
        self.assertEqual(trace["nominal_headroom_bytes"], 37808)
        self.assertTrue(
            self.report["claims"][
                "allocator_fragmentation_or_overhead_is_supported_not_proven"
            ]
        )

    def test_exterior_confirmed_anchor_removes_cabin_race(self) -> None:
        self.assertEqual(
            self.runtime["stock_world_anchor_mode"],
            "--stock-world-lifecycle-exterior-confirmed",
        )
        self.assertEqual(self.runtime["stock_world_anchor_cell"], "16,4")
        self.assertTrue(self.runtime["exterior_anchor_gate_passed"])
        self.assertTrue(self.runtime["exterior_actor_lifecycle_gate_passed"])
        self.assertFalse(self.runtime["exterior_actor_render_gate_passed"])

    def test_observer_is_behavior_preserving(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp1047-ps3-key-map-read-substage-trace-v2.patch"
        ).read_text()
        self.assertIn("Ps3Wp1047KeyMapReadTraceScope", overlay)
        self.assertIn('find("xbase_anim")', overlay)
        self.assertIn("info.available <= 1024u * 1024u", overlay)
        self.assertIn('"reserve_before", count', overlay)
        self.assertNotIn("std::uncaught_exceptions", overlay)
        self.assertFalse(self.runtime["behavior_changing_deep_telemetry_active"])
        self.assertFalse(self.runtime["production_policy_changed"])

    def test_open_gates_and_next_work_are_explicit(self) -> None:
        claims = self.report["claims"]
        self.assertFalse(claims["tes3mp_current_image_exterior_remote_actor_render"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1048")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])


if __name__ == "__main__":
    unittest.main()
