from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1034VerifiedRpcs3DecoderControlsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1034-verified-rpcs3-decoder-controls.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1034-cloud-finish-disabled-interpreter-a8-rpcs3-0001/a8-decoder-controls-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1034-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )

    def test_runner_evidence_boundary_is_repaired(self) -> None:
        repair = self.report["runner_evidence_repair"]
        self.assertTrue(repair["explicit_selection_for_every_run"])
        self.assertTrue(repair["observed_decoder_parsed_from_rpcs3_log"])
        self.assertTrue(repair["requested_observed_mismatch_fails_gate"])
        self.assertFalse(repair["production_behavior_changed"])

    def test_both_controls_retain_the_exact_image(self) -> None:
        matched = self.report["matched_control"]
        self.assertEqual(
            matched["eboot_sha256_each"],
            "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3",
        )
        self.assertTrue(matched["content_and_instrumentation_matched"])
        self.assertTrue(matched["single_player_route_passed_each"])

    def test_requested_and_observed_decoders_match(self) -> None:
        controls = self.report["controls"]
        self.assertEqual(
            controls["recompiler"]["observed_decoder"], "Recompiler (LLVM)"
        )
        self.assertEqual(
            controls["interpreter"]["observed_decoder"], "Interpreter (static)"
        )
        self.assertTrue(controls["recompiler"]["llvm_compilation_observed"])
        self.assertFalse(controls["interpreter"]["llvm_compilation_observed"])

    def test_both_decoder_frames_are_clean(self) -> None:
        for control in self.report["controls"].values():
            self.assertEqual(control["high_chroma_pixels"], 0)
            self.assertEqual(control["saturated_primary_pixels"], 0)
            self.assertTrue(control["passed"])

    def test_later_interpreter_entry_refutes_sufficiency(self) -> None:
        interpreter = self.report["controls"]["interpreter"]
        self.assertGreater(interpreter["native_world_requested_frame"], 173)
        hypotheses = self.report["hypothesis_results"]
        self.assertFalse(hypotheses["delayed_native_world_entry_is_sufficient"])
        self.assertFalse(hypotheses["decoder_mode_proven_as_corruption_cause"])

    def test_formal_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 11)
        self.assertEqual(self.formal["checks_total"], 11)
        self.assertFalse(
            self.formal["conclusions"]["a8_corruption_reproduced"]
        )

    def test_tes3mp_is_the_next_independent_emulator_gate(self) -> None:
        follow_on = self.report["selected_follow_on"]
        self.assertEqual(follow_on["work_package"], "WP-1035")
        self.assertTrue(follow_on["tes3mp_server_observed_alive"])
        self.assertFalse(follow_on["hardware_test_required"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1035")

    def test_physical_claims_remain_open(self) -> None:
        claims = self.report["claims"]
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])
        self.assertFalse(self.audit["completion_claimed"])


if __name__ == "__main__":
    unittest.main()
