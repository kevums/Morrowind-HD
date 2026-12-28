from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1109AtmosphereCullRepairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1109-base-morrowind-atmosphere-cull-repair-rpcs3-0001/atmosphere-cull-repair-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1109-atmosphere-cull-repair.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1109-owned-base-morrowind-atmosphere-cull-repair-rpcs3-v1/result.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 5)
        self.assertEqual(self.verification["checks_total"], 5)

    def test_cull_only_repair_is_rejected(self) -> None:
        self.assertFalse(self.verification["cull_only_repair_accepted"])
        self.assertTrue(self.verification["production_alpha_blend_is_remaining_discriminator"])
        self.assertEqual(self.verification["next_candidate"], "two_sided_opaque_atmosphere_pass0")
        self.assertFalse(self.report["decision"]["cull_only_repair_accepted"])

    def test_ordinary_panorama_remains_blank(self) -> None:
        panorama = self.verification["panorama"]
        self.assertEqual(panorama["top_left_rgb"], [245, 235, 224])
        self.assertEqual(panorama["blank_background_pixels"], 48766)
        self.assertEqual(panorama["wp1108_sky_blue_pixels"], 0)
        self.assertEqual(panorama["diagnostic_magenta_pixels"], 0)

    def test_repair_scope_is_compiled_and_staged(self) -> None:
        self.assertTrue(self.stage["atmosphere_cull_repair_release_default"])
        self.assertEqual(self.stage["atmosphere_pass0_applied_cull_mode"], "none")
        self.assertTrue(self.stage["cloud_pass2_cull_mode_preserved"])
        self.assertTrue(self.stage["non_sky_cull_mode_preserved"])
        self.assertEqual(self.report["repair"]["runtime_marker_count"], 1)
        self.assertEqual(self.report["repair"]["source_blend_mode"], "alpha")

    def test_world_and_hardware_boundaries_remain_open(self) -> None:
        self.assertTrue(self.report["panorama"]["buildings_visible"])
        self.assertTrue(self.report["panorama"]["terrain_visible"])
        self.assertFalse(self.report["panorama"]["atmosphere_visible"])
        self.assertFalse(self.report["panorama"]["foliage_established"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
