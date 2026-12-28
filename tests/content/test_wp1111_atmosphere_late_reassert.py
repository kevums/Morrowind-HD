from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1111AtmosphereLateReassertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1111-base-morrowind-atmosphere-late-reassert-rpcs3-0002/atmosphere-late-reassert-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1111-atmosphere-late-reassert.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1111-owned-base-morrowind-atmosphere-late-reassert-rpcs3-v1/result.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 6)
        self.assertEqual(self.verification["checks_total"], 6)

    def test_late_reassert_is_accepted_for_rpcs3(self) -> None:
        self.assertTrue(self.verification["atmosphere_repair_accepted_on_rpcs3"])
        self.assertTrue(self.report["decision"]["atmosphere_repair_accepted_on_rpcs3"])
        self.assertEqual(
            self.verification["classification"],
            "late_fragment_and_raster_reassert_restores_repeatable_atmosphere_output",
        )

    def test_repaired_panorama_repeats(self) -> None:
        accepted = self.verification["accepted_panorama"]
        repeat = self.verification["repeat_panorama"]
        self.assertEqual(accepted["top_left_rgb"], [117, 160, 215])
        self.assertEqual(accepted["sky_blue_pixels"], 48223)
        self.assertEqual(accepted["black_pixels"], 49)
        self.assertEqual(repeat["top_left_rgb"], [117, 160, 215])
        self.assertEqual(repeat["sky_blue_pixels"], 50586)
        self.assertEqual(repeat["black_pixels"], 38)

    def test_reassert_occurs_after_texture_binding(self) -> None:
        source = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        bind = source.index("if (!bindTexture(mSkyDiffuseSampler")
        late_marker = source.index("OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT")
        draw = source.index("drawSky();", late_marker)
        self.assertLess(bind, late_marker)
        self.assertLess(late_marker, draw)
        self.assertTrue(self.stage["atmosphere_pass0_reassert_after_texture_binding"])

    def test_open_boundaries_are_not_hidden(self) -> None:
        self.assertFalse(self.verification["session_completion_accepted"])
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["foliage_established"])
        self.assertGreater(self.verification["accepted_panorama"]["residual_blank_pixels"], 0)
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
