from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_worldlit_branch_free_primary_frames_wp927 import (
    verify,
)
from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
    _inside_triangle,
)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp927WorldLitBranchFreePrimaryVerifierTest(unittest.TestCase):
    def test_requires_visible_magenta_triangle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytearray(20 * 12 * 3)
            present = bytearray(absent)
            for y, span in (
                (4, range(8, 12)),
                (5, range(7, 13)),
                (6, range(6, 14)),
            ):
                for x in span:
                    offset = (y * 20 + x) * 3
                    present[offset : offset + 3] = b"\xff\x00\xff"
            write_ppm(root / "present.ppm", 20, 12, bytes(present))
            write_ppm(root / "absent.ppm", 20, 12, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertEqual(
                result["classification"],
                "visible_with_worldlit_branch_free_primary",
            )
            self.assertFalse(result["ordinary_single_player_owner_world_visible"])
            self.assertFalse(result["physical_ps3_evidence"])

    def test_rejects_black_rasterization(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = height = 100
            present = bytearray(b"\x40" * (width * height * 3))
            absent = bytes(width * height * 3)
            triangle = ((37.5, 61.0), (62.5, 61.0), (50.0, 36.0))
            for y in range(height):
                for x in range(width):
                    if _inside_triangle(x + 0.5, y + 0.5, *triangle):
                        offset = (y * width + x) * 3
                        present[offset : offset + 3] = b"\x00\x00\x00"
            write_ppm(root / "present.ppm", width, height, bytes(present))
            write_ppm(root / "absent.ppm", width, height, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertTrue(result["worldlit_branch_free_primary_rasterized_black"])

    def test_rejects_eliminated_triangle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(20 * 12 * 3)
            write_ppm(root / "present.ppm", 20, 12, pixels)
            write_ppm(root / "absent.ppm", 20, 12, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertTrue(result["worldlit_branch_free_primary_eliminated"])

    def test_rejects_non_magenta_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytes(20 * 12 * 3)
            present = bytes([255]) * (20 * 12 * 3)
            write_ppm(root / "present.ppm", 20, 12, present)
            write_ppm(root / "absent.ppm", 20, 12, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertEqual(result["classification"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
