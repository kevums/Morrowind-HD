from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_shadow2_secondary_signature_color_frames_wp919 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target() -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            offset = (y * 10 + x) * 3
            pixels[offset : offset + 3] = b"\xff\x00\xff"
    return pixels


class Wp919Shadow2SecondarySignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_secondary_color_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow2 = target()
            signature = bytearray(shadow2)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "shadow2.ppm", bytes(shadow2))
            write_ppm(root / "secondary.ppm", bytes(shadow2))
            write_ppm(root / "signature.ppm", bytes(signature))
            result = compare(
                root / "shadow2.ppm",
                root / "secondary.ppm",
                root / "signature.ppm",
            )
            self.assertTrue(result["passed"])
            self.assertTrue(result["secondary_color_no_side_effect"])

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow2 = target()
            secondary = bytearray(shadow2)
            secondary[0:3] = b"\xff\x00\xff"
            for name, pixels in (
                ("shadow2", shadow2),
                ("secondary", secondary),
                ("signature", secondary),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "shadow2.ppm",
                root / "secondary.ppm",
                root / "signature.ppm",
            )
            self.assertTrue(
                result["secondary_color_reproduces_complete_signature_side_effect"]
            )

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow2 = target()
            secondary = bytearray(shadow2)
            signature = bytearray(shadow2)
            secondary[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (
                ("shadow2", shadow2),
                ("secondary", secondary),
                ("signature", signature),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "shadow2.ppm",
                root / "secondary.ppm",
                root / "signature.ppm",
            )
            self.assertTrue(
                result["secondary_color_reproduces_partial_signature_side_effect"]
            )

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shadow2 = target()
            secondary = bytearray(shadow2)
            offset = (5 * 10 + 5) * 3
            secondary[offset : offset + 3] = b"\x00\x00\x00"
            for name, pixels in (
                ("shadow2", shadow2),
                ("secondary", secondary),
                ("signature", shadow2),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "shadow2.ppm",
                root / "secondary.ppm",
                root / "signature.ppm",
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
