from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_input_view_signature_color_frames_wp915 import compare


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


def target(width: int = 10, height: int = 10) -> bytearray:
    pixels = bytearray(width * height * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            pixels[(y * width + x) * 3 : (y * width + x) * 3 + 3] = b"\xff\x00\xff"
    return pixels


class Wp915InputViewSignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_view_position_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            minimal = target()
            signature = bytearray(minimal)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "minimal.ppm", 10, 10, bytes(minimal))
            write_ppm(root / "view.ppm", 10, 10, bytes(minimal))
            write_ppm(root / "signature.ppm", 10, 10, bytes(signature))
            result = compare(root / "minimal.ppm", root / "view.ppm", root / "signature.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["view_position_output_no_side_effect"])
            self.assertEqual(result["classification"], "view_position_output_no_side_effect")

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            minimal = target()
            view = bytearray(minimal)
            view[0:3] = b"\xff\x00\xff"
            for name, pixels in (("minimal", minimal), ("view", view), ("signature", view)):
                write_ppm(root / f"{name}.ppm", 10, 10, bytes(pixels))
            result = compare(root / "minimal.ppm", root / "view.ppm", root / "signature.ppm")
            self.assertTrue(result["view_position_output_reproduces_complete_signature_side_effect"])

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            minimal = target()
            view = bytearray(minimal)
            signature = bytearray(minimal)
            view[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (("minimal", minimal), ("view", view), ("signature", signature)):
                write_ppm(root / f"{name}.ppm", 10, 10, bytes(pixels))
            result = compare(root / "minimal.ppm", root / "view.ppm", root / "signature.ppm")
            self.assertTrue(result["view_position_output_reproduces_partial_signature_side_effect"])

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            minimal = target()
            view = bytearray(minimal)
            view[(5 * 10 + 5) * 3 : (5 * 10 + 5) * 3 + 3] = b"\x00\x00\x00"
            for name, pixels in (("minimal", minimal), ("view", view), ("signature", minimal)):
                write_ppm(root / f"{name}.ppm", 10, 10, bytes(pixels))
            result = compare(root / "minimal.ppm", root / "view.ppm", root / "signature.ppm")
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
