from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_remote_actor_raster_state_frames_wp900 import verify


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp900RasterStateVerifierTest(unittest.TestCase):
    def test_accepts_bounded_actor_difference_clipped_by_bottom_edge(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytearray(10 * 10 * 3)
            present = bytearray(absent)
            for y in range(4, 10):
                for x in range(4, 6):
                    offset = (y * 10 + x) * 3
                    present[offset : offset + 3] = b"\xff\x00\xff"
            write_ppm(root / "present.ppm", 10, 10, bytes(present))
            write_ppm(root / "absent.ppm", 10, 10, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["touches_vertical_edge"])
            self.assertTrue(result["edge_clipped_localized"])
            self.assertEqual(
                result["classification"], "visible_with_resolved_raster_state"
            )

    def test_accepts_exact_elimination_as_a_classified_outcome(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(10 * 10 * 3)
            write_ppm(root / "present.ppm", 10, 10, pixels)
            write_ppm(root / "absent.ppm", 10, 10, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertEqual(
                result["classification"], "eliminated_by_resolved_raster_state"
            )


if __name__ == "__main__":
    unittest.main()
