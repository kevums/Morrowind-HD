from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from analyze_terrain_surface_wp1302 import MARKER, TTY_MARKER, SELECTOR, inspect_marker, selector_only


class TerrainSurfaceAudit(unittest.TestCase):
    def test_exact_surface_marker(self):
        marker = (MARKER + " schema=1 enabled=1 surface_scope=main_display_only surface_format=a8r8g8b8 "
                  "same_storage=1 ordinary_submission=1 diagnostic_draw=0 diagnostic_clear=0 submission_readback=0")
        tty = TTY_MARKER + " schema=1 enabled=1 surface_format=a8r8g8b8"
        self.assertTrue(inspect_marker(tty, marker))
        self.assertFalse(inspect_marker(marker, marker))
        for old, new in (("a8r8g8b8", "x8r8g8b8"), ("diagnostic_draw=0", "diagnostic_draw=1"),
                         ("main_display_only", "all_targets")):
            changed = marker.replace(old, new)
            self.assertFalse(inspect_marker(tty, changed))
        self.assertFalse(inspect_marker(tty, ""))
        self.assertFalse(inspect_marker("", marker))
        self.assertFalse(inspect_marker(tty.replace("enabled=1", "enabled=0"), marker))
        self.assertFalse(inspect_marker(tty.replace("a8r8g8b8", "x8r8g8b8"), marker))
        self.assertFalse(inspect_marker(tty + "\n" + tty, marker))
        self.assertFalse(inspect_marker(tty, marker + "\n" + marker))

    def test_existing_runtime_uses_distinct_console_and_file_contracts(self):
        evidence = Path(__file__).resolve().parents[2] / "reports/runtime/wp1302-terrain-a8-surface-rpcs3-0001"
        if not (evidence / "TTY.log").is_file():
            self.skipTest("Local RPCS3 evidence is not available")
        self.assertTrue(inspect_marker(
            (evidence / "TTY.log").read_text(encoding="utf-8"),
            (evidence / "openmw_ps3_wp1025_main_display_a8.txt").read_text(encoding="utf-8")))

    def test_only_selector_may_change(self):
        before = {"./USRDIR/EBOOT.BIN": "image", "./settings.cfg": "settings"}
        after = {**before, SELECTOR: "selector"}
        self.assertTrue(selector_only(before, after))
        for changed in ({**after, "./USRDIR/EBOOT.BIN": "new-image"},
                        {**after, "./unreviewed": "extra"}, {SELECTOR: "selector"}, before):
            self.assertFalse(selector_only(before, changed))


if __name__ == "__main__":
    unittest.main()
