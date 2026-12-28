from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_shadow0_shadow1_signature_color_frames_wp917 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target() -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            pixels[(y * 10 + x) * 3 : (y * 10 + x) * 3 + 3] = b"\xff\x00\xff"
    return pixels


class Wp917Shadow0Shadow1SignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_shadow1_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow0 = target()
            signature = bytearray(shadow0)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "shadow0.ppm", bytes(shadow0))
            write_ppm(root / "shadow1.ppm", bytes(shadow0))
            write_ppm(root / "signature.ppm", bytes(signature))
            result = compare(root / "shadow0.ppm", root / "shadow1.ppm", root / "signature.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["shadow1_output_no_side_effect"])

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow0 = target()
            shadow1 = bytearray(shadow0)
            shadow1[0:3] = b"\xff\x00\xff"
            for name, pixels in (("shadow0", shadow0), ("shadow1", shadow1), ("signature", shadow1)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(root / "shadow0.ppm", root / "shadow1.ppm", root / "signature.ppm")
            self.assertTrue(result["shadow1_output_reproduces_complete_signature_side_effect"])

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow0 = target()
            shadow1 = bytearray(shadow0)
            signature = bytearray(shadow0)
            shadow1[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (("shadow0", shadow0), ("shadow1", shadow1), ("signature", signature)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(root / "shadow0.ppm", root / "shadow1.ppm", root / "signature.ppm")
            self.assertTrue(result["shadow1_output_reproduces_partial_signature_side_effect"])

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow0 = target()
            shadow1 = bytearray(shadow0)
            shadow1[(5 * 10 + 5) * 3 : (5 * 10 + 5) * 3 + 3] = b"\x00\x00\x00"
            for name, pixels in (("shadow0", shadow0), ("shadow1", shadow1), ("signature", shadow0)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            self.assertFalse(compare(root / "shadow0.ppm", root / "shadow1.ppm", root / "signature.ppm")["passed"])


if __name__ == "__main__":
    unittest.main()
