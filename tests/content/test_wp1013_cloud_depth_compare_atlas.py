from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1013CloudDepthCompareAtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1013-cloud-depth-compare-atlas.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1013-cloud-depth-compare-atlas-rpcs3-0001/cloud-depth-compare-atlas-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1013-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_same_submit_compare_lattice_is_exact(self) -> None:
        self.assertIn("wp1013-cloud-depth-compare-atlas.enabled", self.backend)
        self.assertIn("GCM_NEVER, GCM_LESS, GCM_EQUAL, GCM_LEQUAL", self.backend)
        self.assertIn("GCM_GREATER, GCM_GEQUAL, GCM_ALWAYS", self.backend)
        self.assertEqual(sum(band["width"] for band in self.report["diagnostic_boundary"]["bands"]), 1280)

    def test_depth_compare_results_are_exact(self) -> None:
        counts = {
            name: result["changed_pixels"]
            for name, result in self.report["compare_results"].items()
            if isinstance(result, dict)
        }
        self.assertEqual(
            counts,
            {"never": 0, "less": 55160, "equal": 0, "lequal": 56052, "greater": 0, "gequal": 0, "always": 53779},
        )
        self.assertTrue(self.report["finding"]["rsx_depth_compare_behavior_correct"])
        self.assertFalse(self.report["finding"]["depth_is_cloud_visibility_blocker"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 14)
        self.assertEqual(self.formal["checks_total"], 14)
        self.assertEqual(
            self.formal["classification"],
            "live_depth_compare_is_correct_and_not_the_cloud_visibility_blocker",
        )
        self.assertEqual(self.formal["pixel_comparison"]["changed_pixels"], 164991)

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "460ad3fd2ba9865665a39f2835307129d1d5a0d4114392008a5f45644f475a1b",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "8dcaccb6909d90d485388fcefa9693eadbdf5016be28607577a35b04c3825d2a",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1014")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
