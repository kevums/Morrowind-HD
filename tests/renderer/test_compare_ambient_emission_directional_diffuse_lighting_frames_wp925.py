from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_ambient_emission_directional_diffuse_lighting_frames_wp925 import (
    compare,
)


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n10 10\n255\n" + pixels)


def target(color: bytes) -> bytearray:
    pixels = bytearray(10 * 10 * 3)
    for y in range(3, 7):
        for x in range(3, 7):
            offset = (y * 10 + x) * 3
            pixels[offset : offset + 3] = color
    return pixels


class Wp925AmbientEmissionDirectionalDiffuseLightingComparisonTest(
    unittest.TestCase
):
    def test_accepts_expected_magenta_to_white_transition(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ambient = target(b"\xff\x00\xff")
            directional = target(b"\xff\xff\xff")
            lighting = target(b"\x00\x00\x00")
            for name, pixels in (
                ("ambient", ambient),
                ("directional", directional),
                ("lighting", lighting),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "ambient.ppm",
                root / "directional.ppm",
                root / "lighting.ppm",
            )
            self.assertTrue(result["passed"])
            self.assertTrue(result["directional_diffuse_reaches_expected_white"])

    def test_identifies_production_lighting_match(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ambient = target(b"\xff\x00\xff")
            directional = target(b"\x00\x00\x00")
            for name, pixels in (
                ("ambient", ambient),
                ("directional", directional),
                ("lighting", directional),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "ambient.ppm",
                root / "directional.ppm",
                root / "lighting.ppm",
            )
            self.assertTrue(
                result["directional_diffuse_reproduces_production_lighting_frame"]
            )

    def test_identifies_outside_target_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ambient = target(b"\xff\x00\xff")
            directional = target(b"\xff\xff\xff")
            directional[0:3] = b"\xff\xff\xff"
            lighting = target(b"\x00\x00\x00")
            for name, pixels in (
                ("ambient", ambient),
                ("directional", directional),
                ("lighting", lighting),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "ambient.ppm",
                root / "directional.ppm",
                root / "lighting.ppm",
            )
            self.assertTrue(result["directional_diffuse_has_outside_target_effect"])

    def test_rejects_dimension_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "ambient.ppm", bytes(target(b"\xff\x00\xff")))
            write_ppm(root / "directional.ppm", bytes(target(b"\xff\xff\xff")))
            (root / "lighting.ppm").write_bytes(b"P6\n2 2\n255\n" + bytes(12))
            result = compare(
                root / "ambient.ppm",
                root / "directional.ppm",
                root / "lighting.ppm",
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
