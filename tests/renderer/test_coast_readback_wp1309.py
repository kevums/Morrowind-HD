import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("coast_readback", ROOT / "tools/analyze_coast_readback_wp1309.py")
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)
PPM = b"P6\n1280 720\n255\n" + b"\x80\x90\xa0" * (1280 * 720)
MARKER = ("OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured width=1280 height=720 "
          "pixels=921600 image_bytes=2764816 image_written=1 passed=1 "
          "depth_first=0xffffff00 depth_different=536071")


class CoastReadbackTests(unittest.TestCase):
    def test_depth_clear_and_geometry(self):
        self.assertTrue(AUDIT.inspect(MARKER, PPM)["passed"])

    def test_observed_raw_depth_regression(self):
        marker = MARKER.replace("depth_first=0xffffff00 depth_different=536071",
                                "depth_first=0x00000000 depth_different=0")
        self.assertFalse(AUDIT.inspect(marker, PPM)["checks"]["coast_depth_clear_and_geometry_present"])

    def test_clear_only_depth_is_not_geometry(self):
        self.assertFalse(AUDIT.inspect(MARKER.replace("depth_different=536071", "depth_different=0"), PPM)["passed"])

    def test_truncated_color_capture(self):
        self.assertFalse(AUDIT.inspect(MARKER, PPM[:-3])["passed"])

    def test_duplicate_markers_are_ambiguous(self):
        self.assertFalse(AUDIT.inspect(MARKER + "\n" + MARKER, PPM)["passed"])

    def test_missing_depth_count(self):
        self.assertFalse(AUDIT.inspect(MARKER.replace("depth_different=536071", ""), PPM)["passed"])


if __name__ == "__main__":
    unittest.main()
