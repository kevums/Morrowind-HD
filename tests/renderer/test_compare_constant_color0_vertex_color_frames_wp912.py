from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_constant_color0_vertex_color_frames_wp912 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n2 2\n255\n" + pixels)


class Wp912ConstantColor0VertexColorComparisonTest(unittest.TestCase):
    def test_accepts_byte_identical_frames(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = b"\xff\x00\xff" * 4
            write_ppm(root / "constant.ppm", pixels)
            write_ppm(root / "vertex.ppm", pixels)
            result = compare(root / "constant.ppm", root / "vertex.ppm")
            self.assertTrue(result["passed"])
            self.assertEqual(result["differing_pixels"], 0)
            self.assertFalse(result["production_worldlit_input_layout_cleared"])
            self.assertFalse(result["physical_ps3_evidence"])

    def test_rejects_one_pixel_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "constant.ppm", b"\xff\x00\xff" * 4)
            write_ppm(
                root / "vertex.ppm",
                b"\x00\x00\x00" + b"\xff\x00\xff" * 3,
            )
            result = compare(root / "constant.ppm", root / "vertex.ppm")
            self.assertFalse(result["passed"])
            self.assertEqual(result["differing_pixels"], 1)


if __name__ == "__main__":
    unittest.main()
