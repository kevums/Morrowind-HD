from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import verify


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp907SinglePlayerWorldDiagnosticTriangleVerifierTest(unittest.TestCase):
    def test_accepts_known_magenta_triangle_difference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height = 20, 12
            absent = bytearray(width * height * 3)
            present = bytearray(absent)
            for y, span in ((4, range(8, 12)), (5, range(7, 13)), (6, range(6, 14))):
                for x in span:
                    offset = (y * width + x) * 3
                    present[offset : offset + 3] = b"\xff\x00\xff"
            write_ppm(root / "present.ppm", width, height, bytes(present))
            write_ppm(root / "absent.ppm", width, height, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(
                result["visible_with_known_single_player_diagnostic_triangle"]
            )
            self.assertFalse(result["ordinary_single_player_owner_world_visible"])

    def test_accepts_exact_triangle_elimination_without_visibility_claim(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(20 * 12 * 3)
            write_ppm(root / "present.ppm", 20, 12, pixels)
            write_ppm(root / "absent.ppm", 20, 12, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["known_single_player_diagnostic_triangle_eliminated"])

    def test_accepts_outside_lifecycle_change_as_triangle_elimination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height = 20, 12
            absent = bytearray(width * height * 3)
            present = bytearray(absent)
            left, right = int(width * 0.35), width - int(width * 0.35)
            top, bottom = int(height * 0.35), height - int(height * 0.35)
            for y in range(height):
                for x in range(width):
                    if left <= x < right and top <= y < bottom:
                        continue
                    offset = (y * width + x) * 3
                    present[offset : offset + 3] = b"\x17\x28\x28"
            write_ppm(root / "present.ppm", width, height, bytes(present))
            write_ppm(root / "absent.ppm", width, height, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["known_single_player_diagnostic_triangle_eliminated"])

    def test_accepts_expected_black_triangle_silhouette(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height = 100, 60
            absent = bytearray(width * height * 3)
            present = bytearray(b"\x17\x28\x28" * (width * height))
            first = ((-0.25 + 1.0) * width * 0.5, (1.0 + 0.22) * height * 0.5)
            second = ((0.25 + 1.0) * width * 0.5, (1.0 + 0.22) * height * 0.5)
            third = (width * 0.5, (1.0 - 0.28) * height * 0.5)
            from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import _inside_triangle
            for y in range(height):
                for x in range(width):
                    if _inside_triangle(x + 0.5, y + 0.5, first, second, third):
                        offset = (y * width + x) * 3
                        present[offset : offset + 3] = b"\x00\x00\x00"
            write_ppm(root / "present.ppm", width, height, bytes(present))
            write_ppm(root / "absent.ppm", width, height, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["known_single_player_diagnostic_triangle_rasterized"])
            self.assertTrue(
                result["known_single_player_diagnostic_triangle_rasterized_black"]
            )
            self.assertFalse(
                result["visible_with_known_single_player_diagnostic_triangle"]
            )

    def test_rejects_non_magenta_target_change(self) -> None:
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
