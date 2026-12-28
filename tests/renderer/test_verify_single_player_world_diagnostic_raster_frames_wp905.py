from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_single_player_world_diagnostic_raster_frames_wp905 import verify


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp905SinglePlayerWorldDiagnosticRasterVerifierTest(unittest.TestCase):
    def test_accepts_localized_full_diagnostic_difference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absent = bytearray(20 * 12 * 3)
            present = bytearray(absent)
            for y in range(2, 8):
                for x in range(3, 15):
                    offset = (y * 20 + x) * 3
                    present[offset : offset + 3] = b"\xff\x00\xff"
            write_ppm(root / "present.ppm", 20, 12, bytes(present))
            write_ppm(root / "absent.ppm", 20, 12, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(
                result["visible_with_diagnostic_single_player_material_and_raster"]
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
                result["diagnostic_single_player_material_and_raster_eliminated"]
            )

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
