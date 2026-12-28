from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_worldlit_dynamic_branch_free_primary_frames_wp927 import (
    compare,
)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


def frames() -> tuple[int, int, bytes, bytes, bytes]:
    width = 20
    height = 12
    expected = bytearray(b"\x40" * (width * height * 3))
    dynamic = bytearray(expected)
    for y in range(4, 7):
        for x in range(8, 12):
            offset = (y * width + x) * 3
            expected[offset : offset + 3] = b"\xff\x00\xff"
            dynamic[offset : offset + 3] = b"\x00\x00\x00"
    return width, height, bytes(expected), bytes(dynamic), bytes(expected)


class Wp927WorldLitDynamicBranchFreeComparisonTest(unittest.TestCase):
    def test_accepts_expected_magenta_replacing_dynamic_black(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height, expected, dynamic, branch_free = frames()
            for name, pixels in (
                ("expected.ppm", expected),
                ("dynamic.ppm", dynamic),
                ("branch-free.ppm", branch_free),
            ):
                write_ppm(root / name, width, height, pixels)
            result = compare(
                root / "expected.ppm",
                root / "dynamic.ppm",
                root / "branch-free.ppm",
            )
            self.assertTrue(result["passed"])
            self.assertEqual(
                result["classification"],
                "branch_free_primary_reproduces_expected_magenta_and_replaces_dynamic_black",
            )
            self.assertEqual(
                result["expected_magenta_vs_branch_free_differing_pixels"], 0
            )
            self.assertEqual(
                result["dynamic_loop_vs_branch_free_outside_differing_pixels"],
                0,
            )

    def test_rejects_branch_free_color_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height, expected, dynamic, branch_free = frames()
            drifted = bytearray(branch_free)
            drifted[(5 * width + 9) * 3 : (5 * width + 9) * 3 + 3] = b"\xff\xff\xff"
            write_ppm(root / "expected.ppm", width, height, expected)
            write_ppm(root / "dynamic.ppm", width, height, dynamic)
            write_ppm(root / "branch-free.ppm", width, height, bytes(drifted))
            result = compare(
                root / "expected.ppm",
                root / "dynamic.ppm",
                root / "branch-free.ppm",
            )
            self.assertFalse(result["passed"])
            self.assertEqual(
                result["classification"],
                "branch_free_primary_differs_from_expected_magenta",
            )

    def test_rejects_outside_target_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width, height, expected, dynamic, branch_free = frames()
            changed = bytearray(branch_free)
            changed[0:3] = b"\xff\x00\xff"
            write_ppm(root / "expected.ppm", width, height, expected)
            write_ppm(root / "dynamic.ppm", width, height, dynamic)
            write_ppm(root / "branch-free.ppm", width, height, bytes(changed))
            result = compare(
                root / "expected.ppm",
                root / "dynamic.ppm",
                root / "branch-free.ppm",
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
