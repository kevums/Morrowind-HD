from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "tools/verify_remote_actor_ab_frames_wp898.py"
SPEC = importlib.util.spec_from_file_location("verify_wp898", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class VerifyRemoteActorAbFramesWp898Test(unittest.TestCase):
    def test_bounded_world_region_difference_passes(self) -> None:
        width, height = 16, 12
        absent = bytearray(width * height * 3)
        present = bytearray(absent)
        for y in range(2, 4):
            for x in range(3, 7):
                offset = (y * width + x) * 3
                present[offset : offset + 3] = b"\x80\x40\x20"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", width, height, present)
            write_ppm(root / "absent.ppm", width, height, absent)
            result = MODULE.verify(root / "present.ppm", root / "absent.ppm")
        self.assertTrue(result["passed"])
        self.assertEqual(result["differing_pixels"], 8)
        self.assertEqual(
            result["bounding_box"], {"x": 3, "y": 2, "width": 4, "height": 2}
        )

    def test_identical_frames_fail(self) -> None:
        pixels = bytes(8 * 8 * 3)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", 8, 8, pixels)
            write_ppm(root / "absent.ppm", 8, 8, pixels)
            result = MODULE.verify(root / "present.ppm", root / "absent.ppm")
        self.assertFalse(result["passed"])
        self.assertEqual(result["differing_pixels"], 0)

    def test_dimension_mismatch_fails_without_comparison(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "present.ppm", 8, 8, bytes(8 * 8 * 3))
            write_ppm(root / "absent.ppm", 4, 4, bytes(4 * 4 * 3))
            result = MODULE.verify(root / "present.ppm", root / "absent.ppm")
        self.assertFalse(result["passed"])
        self.assertFalse(result["dimensions_match"])


if __name__ == "__main__":
    unittest.main()
