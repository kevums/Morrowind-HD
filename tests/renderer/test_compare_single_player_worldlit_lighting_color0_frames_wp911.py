from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_single_player_worldlit_lighting_color0_frames_wp911 import compare
from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
    _inside_triangle,
)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp911WorldLitLightingColor0ComparisonTest(unittest.TestCase):
    def make_pair(self, root: Path, outside_drift: bool = False) -> tuple[Path, Path]:
        width = 100
        height = 100
        worldlit = bytearray(b"\x40" * (width * height * 3))
        color0 = bytearray(worldlit)
        triangle = ((37.5, 61.0), (62.5, 61.0), (50.0, 36.0))
        for y in range(height):
            for x in range(width):
                if _inside_triangle(x + 0.5, y + 0.5, *triangle):
                    offset = (y * width + x) * 3
                    worldlit[offset : offset + 3] = b"\x00\x00\x00"
                    color0[offset : offset + 3] = b"\xff\x00\xff"
        if outside_drift:
            color0[0:3] = b"\xff\xff\xff"
        first = root / "worldlit.ppm"
        second = root / "color0.ppm"
        write_ppm(first, width, height, bytes(worldlit))
        write_ppm(second, width, height, bytes(color0))
        return first, second

    def test_accepts_exact_black_to_magenta_triangle_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first, second = self.make_pair(Path(directory))
            result = compare(first, second)
            self.assertTrue(result["passed"])
            self.assertEqual(result["outside_triangle_differing_pixels"], 0)
            self.assertEqual(
                result["triangle_pixels"], result["triangle_differing_pixels"]
            )
            self.assertFalse(result["physical_ps3_evidence"])

    def test_rejects_any_outside_triangle_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first, second = self.make_pair(Path(directory), outside_drift=True)
            result = compare(first, second)
            self.assertFalse(result["passed"])
            self.assertEqual(result["outside_triangle_differing_pixels"], 1)


if __name__ == "__main__":
    unittest.main()
