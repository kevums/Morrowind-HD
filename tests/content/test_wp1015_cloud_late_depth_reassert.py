from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1015CloudLateDepthReassertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1015-cloud-late-depth-reassert.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1015-cloud-late-depth-reassert-rpcs3-0001/cloud-late-depth-reassert-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1015-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_exact_two_command_boundary_is_encoded(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertEqual(boundary["changed_commands"], ["depth-test enable", "depth function LEQUAL"])
        self.assertIn("wp1015-cloud-late-depth-reassert.enabled", self.backend)
        self.assertIn("changed_commands=depth_test_enable_and_depth_func_only", self.backend)

    def test_reassert_delta_is_exact(self) -> None:
        pixels = self.report["pixel_comparison"]
        self.assertEqual(pixels["changed_pixels"], 5346)
        self.assertEqual(pixels["difference_bounds"], [0, 0, 1279, 46])
        self.assertEqual(pixels["maximum_channel_delta"], 1)
        self.assertEqual(pixels["unique_deltas"], 1)
        self.assertEqual(pixels["exact_delta"], [0, -1, -1])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 14)
        self.assertEqual(self.formal["checks_total"], 14)
        self.assertEqual(
            self.formal["classification"],
            "late_depth_enable_lequal_reassert_only_activates_production_cloud_pixels",
        )
        self.assertEqual(
            self.formal["production_repair_candidate"],
            "reassert_depth_test_enable_and_lequal_immediately_before_draw",
        )

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "ff8e8bcfa1521107e59938f22805a226b070115c51b59a58b8fbe4b9ddea8551",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "133500f4f22d33c5d7ae2d8a8a47d54a4038e40a42c2065533924e062f709006",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1016")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
