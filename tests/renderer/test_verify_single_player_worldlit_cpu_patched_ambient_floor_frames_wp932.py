from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
    _inside_triangle,
)
from tools.verify_single_player_worldlit_cpu_patched_ambient_floor_frames_wp932 import (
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


class Wp932WorldlitCpuPatchedAmbientFloorVerifierTest(unittest.TestCase):
    def run_verify(self, present: bytes, absent: bytes) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", 100, 60, present)
            write_ppm(root / "absent.ppm", 100, 60, absent)
            return verify(root / "present.ppm", root / "absent.ppm")

    def test_accepts_cpu_patched_ambient_floor_white(self) -> None:
        result = self.run_verify(
            triangle_frame(100, 60, b"\xff\xff\xff"), bytes(100 * 60 * 3)
        )
        self.assertTrue(result["passed"])
        self.assertTrue(
            result["visible_with_cpu_patched_ambient_floor_fragment"]
        )
        self.assertEqual(result["fragment_constant_path"], "epoch_cpu_patch")
        self.assertFalse(result["physical_ps3_evidence"])

    def test_rejects_magenta_when_cpu_patch_was_not_visible(self) -> None:
        result = self.run_verify(
            triangle_frame(100, 60, b"\xff\x00\xff"), bytes(100 * 60 * 3)
        )
        self.assertFalse(result["passed"])
        self.assertTrue(result["cpu_patched_ambient_floor_not_visible"])

    def test_rejects_black_fragment(self) -> None:
        result = self.run_verify(
            triangle_frame(100, 60, b"\x00\x00\x00"), bytes(100 * 60 * 3)
        )
        self.assertFalse(result["passed"])
        self.assertTrue(
            result["cpu_patched_ambient_floor_fragment_rasterized_black"]
        )

    def test_rejects_eliminated_fragment(self) -> None:
        black = bytes(100 * 60 * 3)
        result = self.run_verify(black, black)
        self.assertFalse(result["passed"])
        self.assertTrue(result["cpu_patched_ambient_floor_fragment_eliminated"])


if __name__ == "__main__":
    unittest.main()
