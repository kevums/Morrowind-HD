from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_repaired_frames_wp933 import verify


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp933RepairedSinglePlayerWorldVerifierTest(unittest.TestCase):
    def test_accepts_scene_filling_world_difference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytes(20 * 12 * 3)
            present = bytearray(absent)
            for y in range(12):
                for x in range(20):
                    value = 16 + (x * 7 + y * 11) % 96
                    offset = (y * 20 + x) * 3
                    present[offset : offset + 3] = bytes(
                        (value, value // 2, value // 3)
                    )
            write_ppm(root / "present.ppm", 20, 12, bytes(present))
            write_ppm(root / "absent.ppm", 20, 12, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["scene_filling_world_difference_allowed"])
            self.assertTrue(result["capture_controls_required_externally"])
            self.assertEqual(
                result["classification"],
                "ordinary_single_player_owner_world_visible",
            )

    def test_accepts_exact_elimination_as_decisive(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = bytes(20 * 12 * 3)
            write_ppm(root / "present.ppm", 20, 12, pixels)
            write_ppm(root / "absent.ppm", 20, 12, pixels)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertFalse(result["ordinary_single_player_owner_world_visible"])
            self.assertEqual(
                result["classification"],
                "ordinary_single_player_owner_world_eliminated",
            )

    def test_rejects_tiny_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytearray(20 * 12 * 3)
            present = bytearray(absent)
            present[:3] = b"\xff\xff\xff"
            write_ppm(root / "present.ppm", 20, 12, bytes(present))
            write_ppm(root / "absent.ppm", 20, 12, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertEqual(result["classification"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
