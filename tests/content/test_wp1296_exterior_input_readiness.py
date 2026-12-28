"""An old, partial, or zero-draw marker must not release the full-GOTY input helper."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("exterior_helper", ROOT / "scripts/wp1194-vgamepad-exterior-entry.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


class InputReadiness(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "world.txt"
        self.start = 1700000000000000000
        self.marker = "OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=7 draws=6 mapped=6 submitted=6 geometry_uploads=6\n"

    def write(self, value, delta=1_000_000):
        self.path.write_text(value)
        os.utime(self.path, ns=(self.start+delta, self.start+delta))

    def test_missing_marker_waits(self):
        self.assertFalse(helper.fresh_world_marker(self.path, self.start))

    def test_stale_marker_waits(self):
        self.write(self.marker, -1_000_000)
        self.assertFalse(helper.fresh_world_marker(self.path, self.start))

    def test_incomplete_or_zero_submission_waits(self):
        for marker in (self.marker.rstrip(), self.marker.replace("submitted=6", "submitted=0"),
                       self.marker.replace("schema=1", "schema=0"), ""):
            self.write(marker)
            self.assertFalse(helper.fresh_world_marker(self.path, self.start))

    def test_current_complete_world_releases_input(self):
        self.write(self.marker)
        self.assertTrue(helper.fresh_world_marker(self.path, self.start))


if __name__ == "__main__":
    unittest.main()
