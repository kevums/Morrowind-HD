from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1011CloudWposDepthTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1011-cloud-wpos-depth-scale.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1011-cloud-wpos-depth-rpcs3-0001/cloud-wpos-depth-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1011-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/diagnostic_wpos_depth.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_wpos_diagnostic_preserves_exact_geometry_and_mvp_route(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertTrue(boundary["same_submit"])
        self.assertIn("exact pass 2 sky vertex program", boundary["source_draw"])
        self.assertEqual(
            boundary["diagnostic_state"],
            "depth disabled, culling disabled, blending disabled",
        )
        self.assertIn("fragmentPosition : WPOS", self.shader)
        self.assertIn("mDiagnosticWposDepthFragmentProgram", self.backend)

    def test_changed_palette_is_exact_and_normalized_near_one(self) -> None:
        self.assertEqual(
            self.report["encoded_changed_palette"],
            [
                {"rgb": [254, 1, 0], "pixels": 3421},
                {"rgb": [255, 1, 0], "pixels": 382851},
            ],
        )
        finding = self.report["finding"]
        self.assertTrue(finding["wpos_depth_is_normalized_near_one"])
        self.assertFalse(finding["wpos_depth_is_raw_d24_or_large_fixed_point"])
        self.assertFalse(finding["exactly_one_vs_small_overshoot_resolved"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 12)
        self.assertEqual(self.formal["checks_total"], 12)
        self.assertEqual(
            self.formal["classification"],
            "wpos_depth_is_normalized_near_one_not_raw_fixed_point",
        )
        self.assertEqual(self.formal["pixel_comparison"]["changed_pixels"], 386272)
        self.assertEqual(
            self.formal["pixel_comparison"]["difference_bounds"], [0, 0, 1279, 397]
        )

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "aa6034f1a001af0be5d04df15a188163347f0736e5547f13a59cfb8d3c821aa2",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "24039805195cbd8096ace7866121aa2dab8cd5a813f7ba4bc66515d5acd175e6",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["destination_grid"], [16, 4])
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1012")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
