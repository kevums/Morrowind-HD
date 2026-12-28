from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_clean_exterior_actor_frames_wp1050 import verify


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp1050CleanExteriorActorFrameVerifierTest(unittest.TestCase):
    def test_accepts_coherent_actor_over_low_level_full_frame_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 160
            height = 120
            absent = bytearray([10] * width * height * 3)
            present = bytearray([11] * width * height * 3)
            for y in range(60, 120):
                for x in range(70, 100):
                    offset = (y * width + x) * 3
                    present[offset : offset + 3] = b"\x90\x70\x50"
            write_ppm(root / "present.ppm", width, height, bytes(present))
            write_ppm(root / "absent.ppm", width, height, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["background_drift_observed"])
            self.assertTrue(result["actor_contribution_isolated"])
            self.assertGreaterEqual(
                result["largest_substantial_component"]["pixels"], 1_000
            )

    def test_rejects_broad_high_magnitude_scene_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 160
            height = 120
            absent = bytearray([10] * width * height * 3)
            present = bytearray(absent)
            for y in range(10):
                for x in range(width):
                    offset = (y * width + x) * 3
                    present[offset : offset + 3] = b"\xf0\xf0\xf0"
            write_ppm(root / "present.ppm", width, height, bytes(present))
            write_ppm(root / "absent.ppm", width, height, bytes(absent))
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertFalse(result["actor_sized_bounding_box"])

    def test_rejects_only_low_level_background_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 160
            height = 120
            absent = bytes([10] * width * height * 3)
            present = bytes([11] * width * height * 3)
            write_ppm(root / "present.ppm", width, height, present)
            write_ppm(root / "absent.ppm", width, height, absent)
            result = verify(root / "present.ppm", root / "absent.ppm")
            self.assertFalse(result["passed"])
            self.assertEqual(result["substantial_differing_pixels"], 0)


if __name__ == "__main__":
    unittest.main()
