from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_diagnostic_bounds_frames_wp906 import verify


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp906SinglePlayerWorldDiagnosticBoundsVerifierTest(unittest.TestCase):
    def test_accepts_localized_bounds_transformed_difference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytearray(20 * 12 * 3)
            present = bytearray(absent)
            for y in range(3, 9):
                for x in range(5, 16):
                    offset = (y * 20 + x) * 3
                    present[offset : offset + 3] = b"\xff\x00\xff"
            write_ppm(root / "present.ppm", 20, 12, bytes(present))
            write_ppm(root / "absent.ppm", 20, 12, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(
                result["visible_with_diagnostic_single_player_bounds_transform"]
            )
            self.assertFalse(result["ordinary_single_player_owner_world_visible"])

    def test_accepts_exact_elimination_without_visibility_claim(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(20 * 12 * 3)
            write_ppm(root / "present.ppm", 20, 12, pixels)
            write_ppm(root / "absent.ppm", 20, 12, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(
                result["diagnostic_single_player_bounds_transform_eliminated"]
            )

    def test_accepts_outside_pass_lifecycle_change_when_target_is_identical(self) -> None:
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
            self.assertTrue(
                result["diagnostic_single_player_bounds_transform_eliminated"]
            )
            self.assertTrue(result["world_pass_lifecycle_difference_observed"])
            self.assertEqual(result["diagnostic_target_differing_pixels"], 0)

    def test_rejects_broad_change(self) -> None:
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
