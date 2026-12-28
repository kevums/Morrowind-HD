from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_shadow1_shadow2_signature_color_frames_wp918 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target() -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            pixels[(y * 10 + x) * 3 : (y * 10 + x) * 3 + 3] = b"\xff\x00\xff"
    return pixels


class Wp918Shadow1Shadow2SignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_shadow2_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow1 = target()
            signature = bytearray(shadow1)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "shadow1.ppm", bytes(shadow1))
            write_ppm(root / "shadow2.ppm", bytes(shadow1))
            write_ppm(root / "signature.ppm", bytes(signature))
            result = compare(root / "shadow1.ppm", root / "shadow2.ppm", root / "signature.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["shadow2_output_no_side_effect"])

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow1 = target()
            shadow2 = bytearray(shadow1)
            shadow2[0:3] = b"\xff\x00\xff"
            for name, pixels in (("shadow1", shadow1), ("shadow2", shadow2), ("signature", shadow2)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            self.assertTrue(compare(root / "shadow1.ppm", root / "shadow2.ppm", root / "signature.ppm")["shadow2_output_reproduces_complete_signature_side_effect"])

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow1 = target()
            shadow2 = bytearray(shadow1)
            signature = bytearray(shadow1)
            shadow2[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (("shadow1", shadow1), ("shadow2", shadow2), ("signature", signature)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            self.assertTrue(compare(root / "shadow1.ppm", root / "shadow2.ppm", root / "signature.ppm")["shadow2_output_reproduces_partial_signature_side_effect"])

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow1 = target()
            shadow2 = bytearray(shadow1)
            shadow2[(5 * 10 + 5) * 3 : (5 * 10 + 5) * 3 + 3] = b"\x00\x00\x00"
            for name, pixels in (("shadow1", shadow1), ("shadow2", shadow2), ("signature", shadow1)):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            self.assertFalse(compare(root / "shadow1.ppm", root / "shadow2.ppm", root / "signature.ppm")["passed"])


if __name__ == "__main__":
    unittest.main()
