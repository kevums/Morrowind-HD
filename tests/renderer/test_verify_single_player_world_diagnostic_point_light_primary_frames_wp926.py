from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_diagnostic_point_light_primary_frames_wp926 import (
    verify,
)
from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
    _inside_triangle,
)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


def triangle_frame(color: bytes, background: int = 64) -> tuple[int, int, bytes]:
    width = height = 100
    pixels = bytearray(bytes([background]) * (width * height * 3))
    triangle = ((37.5, 61.0), (62.5, 61.0), (50.0, 36.0))
    for y in range(height):
        for x in range(width):
            if _inside_triangle(x + 0.5, y + 0.5, *triangle):
                offset = (y * width + x) * 3
                pixels[offset : offset + 3] = color
    return width, height, bytes(pixels)


class Wp926PointLightPrimaryVerifierTest(unittest.TestCase):
    def test_accepts_expected_white_triangle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height, present = triangle_frame(b"\xff\xff\xff")
            _, _, absent = triangle_frame(b"\x00\x00\x00")
            write_ppm(root / "present.ppm", width, height, present)
            write_ppm(root / "absent.ppm", width, height, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(
                result["visible_with_worldlit_point_light_primary_vertex_color"]
            )
            self.assertFalse(result["physical_ps3_evidence"])

    def test_accepts_black_raster(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height, present = triangle_frame(b"\x00\x00\x00")
            absent = bytes(width * height * 3)
            write_ppm(root / "present.ppm", width, height, present)
            write_ppm(root / "absent.ppm", width, height, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertTrue(
                result["worldlit_point_light_primary_vertex_color_rasterized_black"]
            )

    def test_rejects_eliminated_triangle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(100 * 100 * 3)
            write_ppm(root / "present.ppm", 100, 100, pixels)
            write_ppm(root / "absent.ppm", 100, 100, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertTrue(
                result["worldlit_point_light_primary_vertex_color_eliminated"]
            )

    def test_rejects_nonwhite_visible_triangle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height, present = triangle_frame(b"\xff\x00\xff")
            absent = bytes(width * height * 3)
            write_ppm(root / "present.ppm", width, height, present)
            write_ppm(root / "absent.ppm", width, height, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertEqual(result["classification"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
