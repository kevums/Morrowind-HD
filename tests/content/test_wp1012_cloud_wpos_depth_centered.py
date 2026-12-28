from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1012CloudWposDepthCenteredTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1012-cloud-wpos-depth-centered.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1012-cloud-wpos-depth-centered-rpcs3-0001/cloud-wpos-depth-centered-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1012-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/diagnostic_wpos_depth_centered.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_centered_gain_shader_is_exact(self) -> None:
        self.assertIn("fragmentPosition : WPOS", self.shader)
        self.assertIn("(depth - 0.99) * 100.0", self.shader)
        self.assertIn("(depth - 1.0) * 4096.0 + 0.5", self.shader)
        self.assertIn("(depth - 1.0) * 262144.0 + 0.5", self.shader)
        self.assertIn("wp1012-cloud-wpos-depth-centered.enabled", self.backend)
        self.assertIn("mDiagnosticWposDepthCenteredFragmentProgram", self.backend)

    def test_high_gain_palette_proves_depth_is_strictly_below_one(self) -> None:
        encoded = self.report["centered_encoding"]
        self.assertEqual(encoded["unique_rgb_values"], 40)
        self.assertEqual(encoded["red_minimum"], 203)
        self.assertEqual(encoded["red_maximum"], 242)
        self.assertEqual(encoded["green_values"], [0])
        self.assertEqual(encoded["blue_values"], [0])
        finding = self.report["finding"]
        self.assertTrue(finding["wpos_depth_strictly_below_one"])
        self.assertFalse(finding["wpos_depth_equal_to_one"])
        self.assertFalse(finding["wpos_depth_positive_overshoot"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 12)
        self.assertEqual(self.formal["checks_total"], 12)
        self.assertEqual(
            self.formal["classification"],
            "wpos_depth_is_strictly_below_one_not_equal_or_overshoot",
        )
        self.assertEqual(self.formal["pixel_comparison"]["changed_pixels"], 385785)
        self.assertEqual(
            self.formal["pixel_comparison"]["difference_bounds"], [0, 0, 1279, 306]
        )

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "347cd19613ff280442c7157bf27e17c06b8a69103835998af8c559f76504164f",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "246c6f2bcef1d27d159f6db568c512f62dcbd1354507286f36942ad35f2a5c7a",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["destination_grid"], [16, 4])
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1013")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
