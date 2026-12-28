from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1033A8EnvironmentTimingDifferentialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1033-a8-environment-timing-differential.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0003/a8-environment-timing-diff-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1033-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_exact_environment_is_matched(self) -> None:
        matched = self.report["matched_environment"]
        self.assertTrue(matched["same_eboot_and_stage"])
        self.assertFalse(matched["configuration_difference_found"])
        self.assertFalse(matched["host_resource_contention_telemetry_captured"])

    def test_decoder_metadata_defect_is_exposed(self) -> None:
        defect = self.report["decoder_evidence_defect"]
        self.assertEqual(defect["structured_result_claim_each"], "Recompiler (LLVM)")
        self.assertEqual(defect["rpcs3_log_proof_each"], "Interpreter (static)")
        self.assertTrue(defect["affects_all_four_runs"])
        self.assertFalse(defect["explains_corrupt_vs_clean_difference"])

    def test_corrupt_run_enters_world_later(self) -> None:
        timing = self.report["timing_differential"]
        self.assertEqual(timing["corrupt_native_world_presented_frame"], 174)
        self.assertEqual(timing["clean_native_world_presented_frames"], [152, 151, 151])
        self.assertEqual(timing["delayed_frames_vs_clean"], [22, 23, 23])

    def test_delay_maps_exactly_to_ui_submissions(self) -> None:
        timing = self.report["timing_differential"]
        self.assertEqual(timing["draws_per_delayed_pre_world_frame"], 21)
        self.assertEqual(timing["geometry_uploads_per_delayed_pre_world_frame"], 1)
        self.assertTrue(timing["relation_exact_for_all_three_clean_comparisons"])

    def test_fixed_frame_submission_phase_differs(self) -> None:
        phase = self.report["fixed_frame_submission_phase"]
        self.assertEqual(phase["frame_360_draws_corrupt"], 22568)
        self.assertGreater(min(phase["frame_360_draws_clean"]), 24000)
        self.assertEqual(phase["candidate"], "native_world_entry_frame_and_cumulative_submission_phase")
        self.assertFalse(phase["causal_proof"])

    def test_buffer_parity_is_rejected(self) -> None:
        rejected = self.report["rejected_discriminators"]
        self.assertEqual(rejected["door_readback_buffers"], [1, 0, 0, 1])
        self.assertFalse(rejected["buffer_parity_distinguishes_failure"])

    def test_formal_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertFalse(self.formal["production_repair_selected"])

    def test_next_gate_and_physical_boundaries_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1034")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
