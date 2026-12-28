from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "tools" / "verify_native_world_frame_readback.py"
SPEC = importlib.util.spec_from_file_location("verify_native_world_frame_readback", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"could not load {MODULE_PATH}")
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


def ppm(width: int, height: int, pixels: bytes) -> bytes:
    return f"P6\n{width} {height}\n255\n".encode("ascii") + pixels


class NativeWorldFrameReadbackVerifierTest(unittest.TestCase):
    def test_bottom_ui_and_dim_scanlines_cannot_pass_as_world(self) -> None:
        width = 4
        height = 4
        pixels = bytearray(width * height * 3)
        for x in range(width):
            pixels[x * 3 + 1] = 1
        pixels[((height - 1) * width + 1) * 3 : ((height - 1) * width + 2) * 3] = (
            b"\xff\x00\xff"
        )

        result = VERIFIER.analyze_ppm(
            ppm(width, height, bytes(pixels)),
            expected_width=width,
            expected_height=height,
        )

        self.assertFalse(result["passed"])
        self.assertGreater(result["nonblack_pixels"], 0)
        self.assertEqual(0, result["world_region_nonblack_pixels"])
        self.assertIsNone(result["world_region_bounds"])

    def test_visible_upper_region_pixel_passes(self) -> None:
        width = 4
        height = 4
        pixels = bytearray(width * height * 3)
        offset = (width + 2) * 3
        pixels[offset : offset + 3] = b"\xff\x20\x10"

        result = VERIFIER.analyze_ppm(
            ppm(width, height, bytes(pixels)),
            expected_width=width,
            expected_height=height,
        )

        self.assertTrue(result["passed"])
        self.assertEqual(1, result["world_region_nonblack_pixels"])
        self.assertEqual([2, 1, 2, 1], result["world_region_bounds"])
        self.assertRegex(str(result["fnv1a64"]), r"^[0-9a-f]{16}$")

    def test_ambient_only_primary_color_passes_above_near_black(self) -> None:
        width = 4
        height = 4
        pixels = bytearray(width * height * 3)
        pixels[(width + 1) * 3 : (width + 2) * 3] = b"\x14\x00\x00"

        result = VERIFIER.analyze_ppm(
            ppm(width, height, bytes(pixels)),
            expected_width=width,
            expected_height=height,
        )

        self.assertTrue(result["passed"])
        self.assertEqual(1, result["world_region_nonblack_pixels"])

    def test_noncanonical_or_truncated_ppm_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "canonical binary P6"):
            VERIFIER.analyze_ppm(b"P3\n1 1\n255\n0 0 0\n")
        with self.assertRaisesRegex(ValueError, "pixel payload"):
            VERIFIER.analyze_ppm(b"P6\n1 1\n255\n\0\0")


if __name__ == "__main__":
    unittest.main()
