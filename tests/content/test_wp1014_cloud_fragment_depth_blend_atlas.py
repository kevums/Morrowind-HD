from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1014CloudFragmentDepthBlendAtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1014-cloud-fragment-depth-blend-atlas.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1014-cloud-fragment-depth-blend-atlas-rpcs3-0001/cloud-fragment-depth-blend-atlas-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1014-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_four_condition_lattice_is_exact(self) -> None:
        self.assertIn("wp1014-cloud-fragment-depth-blend-atlas.enabled", self.backend)
        self.assertIn("DepthBlendCondition", self.backend)
        self.assertEqual(sum(band["width"] for band in self.report["diagnostic_boundary"]["bands"]), 1280)
        self.assertEqual(self.report["diagnostic_boundary"]["fragment_program"], "production sky")

    def test_all_production_fragment_conditions_emit_pixels(self) -> None:
        counts = {
            name: result["changed_pixels"]
            for name, result in self.report["condition_results"].items()
        }
        self.assertEqual(
            counts,
            {"lequal_blend_on": 58079, "lequal_blend_off": 97603, "depth_off_blend_on": 69421, "depth_off_blend_off": 95239},
        )
        finding = self.report["finding"]
        self.assertTrue(finding["production_fragment_program_works"])
        self.assertTrue(finding["source_texture_binding_works"])
        self.assertTrue(finding["alpha_blend_output_nonzero"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 17)
        self.assertEqual(self.formal["checks_total"], 17)
        self.assertEqual(
            self.formal["classification"],
            "late_depth_state_reassertion_activates_production_cloud_fragment_output",
        )
        self.assertEqual(self.formal["pixel_comparison"]["changed_pixels"], 320342)

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "5346ccb894538d6cfcf88cf9c9cc6f524949e5664dfe5c7447f427b71cc92850",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "c391d7f17c14ea047e2e7ba7e9fbeb69fbbc2e4637dd3872d8b539d2a289e196",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1015")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
