from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_worldlit_ui_production_fragment_frames_wp928 import compare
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


class Wp928WorldlitUiProductionFragmentComparatorTest(unittest.TestCase):
    def run_compare(
        self,
        ui: bytes,
        dynamic: bytes,
        production: bytes,
        width: int = 100,
        height: int = 60,
    ) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "ui.ppm", width, height, ui)
            write_ppm(root / "dynamic.ppm", width, height, dynamic)
            write_ppm(root / "production.ppm", width, height, production)
            return compare(
                root / "ui.ppm", root / "dynamic.ppm", root / "production.ppm"
            )

    def test_accepts_exact_ui_equivalent_production_output(self) -> None:
        ui = frame(100, 60, b"\xff\x00\xff")
        dynamic = frame(100, 60, b"\x00\x00\x00")
        result = self.run_compare(ui, dynamic, ui)
        self.assertTrue(result["passed"])
        self.assertTrue(result["production_fragment_matches_ui_reference"])
        self.assertTrue(result["branch_free_production_replaces_dynamic_black"])

    def test_accepts_fragment_arithmetic_difference_within_triangle(self) -> None:
        ui = frame(100, 60, b"\xff\x00\xff")
        dynamic = frame(100, 60, b"\x00\x00\x00")
        production = frame(100, 60, b"\xff\x20\xff")
        result = self.run_compare(ui, dynamic, production)
        self.assertTrue(result["passed"])
        self.assertFalse(result["production_fragment_matches_ui_reference"])
        self.assertTrue(result["production_fragment_difference_bounded_to_triangle"])

    def test_rejects_outside_triangle_change(self) -> None:
        ui = frame(100, 60, b"\xff\x00\xff")
        dynamic = frame(100, 60, b"\x00\x00\x00")
        production = bytearray(ui)
        production[0:3] = b"\xff\xff\xff"
        result = self.run_compare(ui, dynamic, bytes(production))
        self.assertFalse(result["passed"])
        self.assertEqual(
            result["classification"],
            "production_fragment_has_outside_triangle_change",
        )

    def test_rejects_missing_dynamic_black_replacement(self) -> None:
        ui = frame(100, 60, b"\xff\x00\xff")
        production = frame(100, 60, b"\xff\x00\xff")
        result = self.run_compare(ui, production, production)
        self.assertFalse(result["passed"])
        self.assertFalse(result["branch_free_production_replaces_dynamic_black"])


if __name__ == "__main__":
    unittest.main()
