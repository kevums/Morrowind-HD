from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_view_shadow0_signature_color_frames_wp916 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target() -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            pixels[(y * 10 + x) * 3 : (y * 10 + x) * 3 + 3] = b"\xff\x00\xff"
    return pixels


class Wp916ViewShadow0SignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_shadow0_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            signature = bytearray(view)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "view.ppm", bytes(view))
            write_ppm(root / "shadow.ppm", bytes(view))
            write_ppm(root / "signature.ppm", bytes(signature))
            result = compare(root / "view.ppm", root / "shadow.ppm", root / "signature.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["shadow0_output_no_side_effect"])

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            shadow = bytearray(view)
            shadow[0:3] = b"\xff\x00\xff"
            for name, pixels in (("view", view), ("shadow", shadow), ("signature", shadow)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(root / "view.ppm", root / "shadow.ppm", root / "signature.ppm")
            self.assertTrue(result["shadow0_output_reproduces_complete_signature_side_effect"])

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            shadow = bytearray(view)
            signature = bytearray(view)
            shadow[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (("view", view), ("shadow", shadow), ("signature", signature)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(root / "view.ppm", root / "shadow.ppm", root / "signature.ppm")
            self.assertTrue(result["shadow0_output_reproduces_partial_signature_side_effect"])

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            shadow = bytearray(view)
            shadow[(5 * 10 + 5) * 3 : (5 * 10 + 5) * 3 + 3] = b"\x00\x00\x00"
            for name, pixels in (("view", view), ("shadow", shadow), ("signature", view)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            self.assertFalse(compare(root / "view.ppm", root / "shadow.ppm", root / "signature.ppm")["passed"])


if __name__ == "__main__":
    unittest.main()
