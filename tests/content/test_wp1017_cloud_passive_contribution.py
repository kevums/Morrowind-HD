from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1017CloudPassiveContributionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1017-cloud-passive-contribution.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1017-cloud-passive-contribution-rpcs3-0001/cloud-passive-contribution-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1017-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_passive_boundary_changes_no_render_state(self) -> None:
        boundary = self.report["passive_boundary"]
        self.assertFalse(boundary["render_state_changed"])
        self.assertFalse(boundary["duplicate_draw"])
        self.assertIn("render_state_changed=0 duplicate_draw=0", self.backend)

    def test_single_ordinary_draw_delta_is_exact(self) -> None:
        pixels = self.report["pixel_comparison"]
        self.assertEqual(pixels["changed_pixels"], 5346)
        self.assertEqual(pixels["difference_bounds"], [0, 0, 1279, 46])
        self.assertEqual(pixels["maximum_channel_delta"], 1)
        self.assertEqual(pixels["exact_delta"], [0, -1, -1])
        self.assertTrue(pixels["matches_wp1015_repair_ab_exactly"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 14)
        self.assertEqual(self.formal["checks_total"], 14)
        self.assertEqual(
            self.formal["classification"],
            "single_ordinary_repaired_cloud_draw_contributes_exact_framebuffer_pixels",
        )
        self.assertTrue(self.formal["ordinary_cloud_framebuffer_contribution_proved"])
        self.assertFalse(self.formal["visual_cloud_correctness_claimed"])

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "c7feb1ab69822f6fd143a390536c7cae7f1412543b8f802f1256f85282caa86f",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "8d47765a265b24b2101d4ce96dc6ae3bd7107330de26400fdbe21b47f6633519",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1018")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["visually_correct_clouds"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
