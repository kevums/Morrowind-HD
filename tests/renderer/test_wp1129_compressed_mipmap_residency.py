from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1129CompressedMipmapResidencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1129-compressed-mipmap-residency.json"
            ).read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 20)
        self.assertEqual(self.report["checks_total"], 20)
        self.assertTrue(all(self.report["checks"].values()))

    def test_reset_is_not_misclassified_as_the_cause(self) -> None:
        diagnosis = self.report["diagnosis"]
        self.assertTrue(diagnosis["source_checkpoint_intact"])
        self.assertFalse(diagnosis["codex_app_reset_corruption_observed"])
        self.assertFalse(diagnosis["grey_screen_caused_by_codex_app_reset"])
        self.assertTrue(diagnosis["first_rejected_texture_aborted_render_bin"])

    def test_repair_restores_the_world_bin(self) -> None:
        broken = self.report["failed_wp1129_v2"]
        repaired = self.report["repaired_wp1129_v3"]
        self.assertEqual(broken["native_world_submissions"], 0)
        self.assertEqual(broken["interior_texture_residents"], 0)
        self.assertEqual(repaired["native_world_leaves"], 469)
        self.assertEqual(repaired["native_world_submissions"], 469)
        self.assertGreater(repaired["interior_texture_residents"], 80)

    def test_repaired_exterior_matches_the_healthy_scale(self) -> None:
        control = self.report["control_wp1128"]
        repaired = self.report["repaired_wp1129_v3"]
        self.assertLess(
            abs(
                repaired["exterior_world_nonblack_pixels"]
                - control["exterior_world_nonblack_pixels"]
            ),
            1_000,
        )
        self.assertGreater(repaired["exterior_nonblack_pixels"], 900_000)
        self.assertGreater(repaired["simulation_fps_average"], 30.0)

    def test_compressed_residency_reduces_memory(self) -> None:
        control = self.report["control_wp1128"]
        repaired = self.report["repaired_wp1129_v3"]
        self.assertLess(
            repaired["interior_texture_native_bytes"],
            control["interior_texture_native_bytes"] // 3,
        )
        self.assertGreaterEqual(
            repaired["texture_memory_reduction_percent_vs_wp1128"], 75.0
        )

    def test_probe_and_real_corpus_are_complete(self) -> None:
        probe = self.report["probe"]
        host = self.report["host_verification"]
        self.assertTrue(probe["passed"])
        self.assertTrue(probe["dxt1_passed"])
        self.assertTrue(probe["dxt23_passed"])
        self.assertTrue(probe["dxt45_passed"])
        self.assertTrue(probe["mip_sampling_passed"])
        self.assertEqual(host["real_dds_corpus_passed"], 5)
        self.assertEqual(host["real_dds_corpus_total"], 5)

    def test_claim_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["promotion"]["hardware_package_created"])
        self.assertFalse(self.report["promotion"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
