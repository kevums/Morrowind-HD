from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_secondary_view_shadows_signature_color_frames_wp920 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target() -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            offset = (y * 10 + x) * 3
            pixels[offset : offset + 3] = b"\xff\x00\xff"
    return pixels


class Wp920SecondaryViewShadowsSignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_view_space_shadow_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secondary = target()
            signature = bytearray(secondary)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "secondary.ppm", bytes(secondary))
            write_ppm(root / "view.ppm", bytes(secondary))
            write_ppm(root / "signature.ppm", bytes(signature))
            result = compare(
                root / "secondary.ppm", root / "view.ppm", root / "signature.ppm"
            )
            self.assertTrue(result["passed"])
            self.assertTrue(result["view_space_shadows_no_side_effect"])

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secondary = target()
            view = bytearray(secondary)
            view[0:3] = b"\xff\x00\xff"
            for name, pixels in (
                ("secondary", secondary), ("view", view), ("signature", view)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "secondary.ppm", root / "view.ppm", root / "signature.ppm"
            )
            self.assertTrue(
                result["view_space_shadows_reproduce_complete_signature_side_effect"]
            )

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secondary = target()
            view = bytearray(secondary)
            signature = bytearray(secondary)
            view[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (
                ("secondary", secondary),
                ("view", view),
                ("signature", signature),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "secondary.ppm", root / "view.ppm", root / "signature.ppm"
            )
            self.assertTrue(
                result["view_space_shadows_reproduce_partial_signature_side_effect"]
            )

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secondary = target()
            view = bytearray(secondary)
            offset = (5 * 10 + 5) * 3
            view[offset : offset + 3] = b"\x00\x00\x00"
            for name, pixels in (
                ("secondary", secondary),
                ("view", view),
                ("signature", secondary),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "secondary.ppm", root / "view.ppm", root / "signature.ppm"
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
