from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1016LateCloudDepthProductionRepairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1016-late-cloud-depth-production-repair.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1016-late-cloud-depth-production-repair-rpcs3-0001/late-cloud-depth-production-repair-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1016-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_production_repair_is_source_preserving(self) -> None:
        repair = self.report["production_repair"]
        self.assertEqual(repair["commands"], ["depth-test enable", "depth function LEQUAL"])
        self.assertFalse(repair["shader_changed"])
        self.assertFalse(repair["texture_changed"])
        self.assertFalse(repair["blend_changed"])
        self.assertIn("WP1015 proved that the same intended state", self.backend)

    def test_ordinary_stage_has_no_causal_rendering_diagnostic(self) -> None:
        self.assertEqual(self.report["stage"]["causal_rendering_diagnostic_sentinels"], [])
        self.assertTrue(self.formal["checks"]["no_causal_rendering_diagnostic_sentinel"])
        self.assertTrue(self.formal["ordinary_production_route_passed"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 10)
        self.assertEqual(self.formal["checks_total"], 10)
        self.assertEqual(
            self.formal["classification"],
            "ordinary_late_depth_state_repair_integrated_and_route_passes",
        )
        self.assertFalse(self.formal["correct_cloud_pixels_claimed"])

    def test_full_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "cd96988d5b0129321d53adad585586a05bb6ad1a83ce108629be0916fbfa44df",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "0cdf9f1b86e867801f8ced830d88bc1cb32a1a620d7980721a00325e38795fca",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1017")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["correct_cloud_pixels"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
