from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_worldlit_magenta_hardcoded_green_frames_wp931 import compare
from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
    _inside_triangle,
)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


def frame(width: int, height: int, triangle_color: bytes) -> bytes:
    pixels = bytearray(b"\x17\x28\x28" * (width * height))
    first = ((-0.25 + 1.0) * width * 0.5, (1.0 + 0.22) * height * 0.5)
    second = ((0.25 + 1.0) * width * 0.5, (1.0 + 0.22) * height * 0.5)
    third = (width * 0.5, (1.0 - 0.28) * height * 0.5)
    for y in range(height):
        for x in range(width):
            if _inside_triangle(x + 0.5, y + 0.5, first, second, third):
                offset = (y * width + x) * 3
                pixels[offset : offset + 3] = triangle_color
    return bytes(pixels)


class Wp931WorldlitMagentaHardcodedGreenComparatorTest(unittest.TestCase):
    def run_compare(self, reference: bytes, green: bytes) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "reference.ppm", 100, 60, reference)
            write_ppm(root / "green.ppm", 100, 60, green)
            return compare(root / "reference.ppm", root / "green.ppm")

    def test_accepts_exact_magenta_to_green_triangle(self) -> None:
        result = self.run_compare(
            frame(100, 60, b"\xff\x00\xff"), frame(100, 60, b"\x00\xff\x00")
        )
        self.assertTrue(result["passed"])
        self.assertTrue(
            result["hardcoded_green_change_exactly_bounded_to_triangle"]
        )

    def test_rejects_outside_triangle_change(self) -> None:
        reference = frame(100, 60, b"\xff\x00\xff")
        green = bytearray(frame(100, 60, b"\x00\xff\x00"))
        green[0:3] = b"\x00\xff\x00"
        result = self.run_compare(reference, bytes(green))
        self.assertFalse(result["passed"])
        self.assertEqual(
            result["classification"], "hardcoded_green_change_escaped_triangle"
        )

    def test_rejects_missing_triangle_change(self) -> None:
        reference = frame(100, 60, b"\xff\x00\xff")
        result = self.run_compare(reference, reference)
        self.assertFalse(result["passed"])
        self.assertGreater(result["missing_triangle_differing_pixels"], 0)


if __name__ == "__main__":
    unittest.main()
