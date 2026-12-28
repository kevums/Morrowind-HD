from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
    _inside_triangle,
)
from tools.verify_single_player_worldlit_production_fragment_frames_wp928 import (
    verify,
)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


def triangle_frame(width: int, height: int, color: bytes) -> bytes:
    pixels = bytearray(b"\x17\x28\x28" * (width * height))
    first = ((-0.25 + 1.0) * width * 0.5, (1.0 + 0.22) * height * 0.5)
    second = ((0.25 + 1.0) * width * 0.5, (1.0 + 0.22) * height * 0.5)
    third = (width * 0.5, (1.0 - 0.28) * height * 0.5)
    for y in range(height):
        for x in range(width):
            if _inside_triangle(x + 0.5, y + 0.5, first, second, third):
                offset = (y * width + x) * 3
                pixels[offset : offset + 3] = color
    return bytes(pixels)


class Wp928WorldlitProductionFragmentVerifierTest(unittest.TestCase):
    def test_accepts_visible_magenta_production_fragment(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", 100, 60, triangle_frame(100, 60, b"\xff\x00\xff"))
            write_ppm(root / "absent.ppm", 100, 60, bytes(100 * 60 * 3))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["visible_with_worldlit_production_fragment"])
            self.assertFalse(result["ordinary_single_player_owner_world_visible"])
            self.assertFalse(result["physical_ps3_evidence"])

    def test_rejects_rasterized_black_production_fragment(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", 100, 60, triangle_frame(100, 60, b"\x00\x00\x00"))
            write_ppm(root / "absent.ppm", 100, 60, bytes(100 * 60 * 3))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertTrue(result["worldlit_production_fragment_rasterized_black"])

    def test_rejects_eliminated_production_fragment(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(100 * 60 * 3)
            write_ppm(root / "present.ppm", 100, 60, pixels)
            write_ppm(root / "absent.ppm", 100, 60, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertTrue(result["worldlit_production_fragment_eliminated"])

    def test_rejects_nonmagenta_target_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", 100, 60, triangle_frame(100, 60, b"\xff\xff\xff"))
            write_ppm(root / "absent.ppm", 100, 60, bytes(100 * 60 * 3))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertEqual(result["classification"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
