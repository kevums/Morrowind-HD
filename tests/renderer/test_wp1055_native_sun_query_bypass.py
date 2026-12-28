from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp1055-ps3-native-sun-query-bypass.patch"
)
CRASH_LOG = (
    ROOT
    / "reports"
    / "runtime"
    / "wp1055-owned-goty-canonical-race-traversal-rpcs3-0010"
    / "RPCS3.log"
)


class NativeSunQueryBypassTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.crash_log = CRASH_LOG.read_text(encoding="utf-8")

    def test_rejected_run_localizes_fatal_exterior_query_path(self) -> None:
        self.assertIn("VM: Access violation reading location 0x0", self.crash_log)
        self.assertIn("Emulation has been frozen!", self.crash_log)

    def test_ps3_keeps_sun_disc_but_omits_legacy_query_and_glare_graph(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_SUN_OCCLUSION_POLICY schema=1", self.overlay)
        self.assertIn("queries=0 flash=0 glare=0", self.overlay)
        self.assertIn("#else", self.overlay)
        ps3_branch = self.overlay.index("#if defined(__PSL1GHT__)", 200)
        legacy_branch = self.overlay.index("#else", ps3_branch)
        legacy_flash = self.overlay.index("createSunFlash(imageManager)")
        legacy_glare = self.overlay.index("createSunGlare()")
        branch_end = self.overlay.index("#endif", legacy_branch)
        self.assertLess(ps3_branch, legacy_branch)
        self.assertLess(legacy_branch, legacy_flash)
        self.assertLess(legacy_flash, legacy_glare)
        self.assertLess(legacy_glare, branch_end)

    def test_absent_optional_glare_nodes_are_null_safe(self) -> None:
        self.assertIn("if (mSunGlareNode)", self.overlay)
        self.assertIn("if (mSunFlashNode)", self.overlay)


if __name__ == "__main__":
    unittest.main()
