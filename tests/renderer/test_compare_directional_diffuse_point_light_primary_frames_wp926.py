from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_directional_diffuse_point_light_primary_frames_wp926 import (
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


class Wp926DirectionalPointLightPrimaryComparisonTest(unittest.TestCase):
    def test_accepts_matching_white_and_black_production_delta(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            directional = target(b"\xff\xff\xff")
            point = target(b"\xf0\xff\xff")
            black = target(b"\x00\x00\x00")
            for name, pixels in (
                ("directional", directional),
                ("point", point),
                ("production", black),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "directional.ppm",
                root / "point.ppm",
                root / "production.ppm",
            )
            self.assertTrue(result["passed"])
            self.assertTrue(
                result[
                    "point_light_primary_reaches_distance_shaded_expected_white"
                ]
            )

    def test_rejects_point_color_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "directional.ppm", bytes(target(b"\xff\xff\xff")))
            write_ppm(root / "point.ppm", bytes(target(b"\xff\x00\xff")))
            write_ppm(root / "production.ppm", bytes(target(b"\x00\x00\x00")))
            result = compare(
                root / "directional.ppm",
                root / "point.ppm",
                root / "production.ppm",
            )
            self.assertFalse(result["passed"])
            self.assertEqual(
                result["classification"],
                "point_light_primary_changes_channels_unexpectedly",
            )

    def test_rejects_outside_target_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            directional = target(b"\xff\xff\xff")
            point = target(b"\xf0\xff\xff")
            production = target(b"\x00\x00\x00")
            production[0:3] = b"\xff\xff\xff"
            for name, pixels in (
                ("directional", directional),
                ("point", point),
                ("production", production),
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "directional.ppm",
                root / "point.ppm",
                root / "production.ppm",
            )
            self.assertFalse(result["passed"])
            self.assertTrue(
                result["point_light_primary_vs_production_outside_differing_pixels"]
            )

    def test_rejects_dimension_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "directional.ppm", bytes(target(b"\xff\xff\xff")))
            write_ppm(root / "point.ppm", bytes(target(b"\xff\xff\xff")))
            (root / "production.ppm").write_bytes(
                b"P6\n2 2\n255\n" + bytes(12)
            )
            result = compare(
                root / "directional.ppm",
                root / "point.ppm",
                root / "production.ppm",
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
