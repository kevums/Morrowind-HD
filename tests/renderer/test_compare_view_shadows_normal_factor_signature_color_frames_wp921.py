from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_view_shadows_normal_factor_signature_color_frames_wp921 import (
    compare,
)


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target() -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            offset = (y * 10 + x) * 3
            pixels[offset : offset + 3] = b"\xff\x00\xff"
    return pixels


class Wp921ViewShadowsNormalFactorSignatureComparisonTest(unittest.TestCase):
    def test_accepts_no_normal_factor_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            signature = bytearray(view)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "view.ppm", bytes(view))
            write_ppm(root / "removed.ppm", bytes(view))
            write_ppm(root / "signature.ppm", bytes(signature))
            result = compare(
                root / "view.ppm", root / "removed.ppm", root / "signature.ppm"
            )
            self.assertTrue(result["passed"])
            self.assertTrue(result["normal_factor_removal_no_side_effect"])

    def test_identifies_complete_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            removed = bytearray(view)
            removed[0:3] = b"\xff\x00\xff"
            for name, pixels in (
                ("view", view), ("removed", removed), ("signature", removed)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "view.ppm", root / "removed.ppm", root / "signature.ppm"
            )
            self.assertTrue(
                result[
                    "normal_factor_removal_reproduces_complete_signature_side_effect"
                ]
            )

    def test_identifies_partial_signature_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            removed = bytearray(view)
            signature = bytearray(view)
            removed[0:3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            signature[3:6] = b"\xff\x00\xff"
            for name, pixels in (
                ("view", view), ("removed", removed), ("signature", signature)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "view.ppm", root / "removed.ppm", root / "signature.ppm"
            )
            self.assertTrue(
                result[
                    "normal_factor_removal_reproduces_partial_signature_side_effect"
                ]
            )

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            view = target()
            removed = bytearray(view)
            offset = (5 * 10 + 5) * 3
            removed[offset : offset + 3] = b"\x00\x00\x00"
            for name, pixels in (
                ("view", view), ("removed", removed), ("signature", view)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "view.ppm", root / "removed.ppm", root / "signature.ppm"
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
