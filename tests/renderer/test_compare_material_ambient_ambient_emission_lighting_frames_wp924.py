from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_material_ambient_ambient_emission_lighting_frames_wp924 import (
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


class Wp924MaterialAmbientEmissionLightingComparisonTest(unittest.TestCase):
    def test_accepts_known_magenta_match(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            baseline = target()
            lighting = bytearray(baseline)
            lighting[(4 * 10 + 4) * 3 : (4 * 10 + 4) * 3 + 3] = b"\x00\x00\x00"
            for name, pixels in (
                ("baseline", baseline), ("probe", baseline), ("lighting", lighting)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "baseline.ppm", root / "probe.ppm", root / "lighting.ppm"
            )
            self.assertTrue(result["passed"])
            self.assertTrue(
                result["ambient_emission_addition_reproduces_known_magenta"]
            )

    def test_identifies_production_lighting_match(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            baseline = target()
            probe = bytearray(baseline)
            probe[(4 * 10 + 4) * 3 : (4 * 10 + 4) * 3 + 3] = b"\x00\x00\x00"
            for name, pixels in (
                ("baseline", baseline), ("probe", probe), ("lighting", probe)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "baseline.ppm", root / "probe.ppm", root / "lighting.ppm"
            )
            self.assertTrue(
                result[
                    "ambient_emission_addition_reproduces_production_lighting_frame"
                ]
            )

    def test_identifies_outside_target_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            baseline = target()
            probe = bytearray(baseline)
            probe[0:3] = b"\xff\x00\xff"
            lighting = bytearray(baseline)
            for name, pixels in (
                ("baseline", baseline), ("probe", probe), ("lighting", lighting)
            ):
                write_ppm(root / f"{name}.ppm", bytes(pixels))
            result = compare(
                root / "baseline.ppm", root / "probe.ppm", root / "lighting.ppm"
            )
            self.assertTrue(
                result["ambient_emission_addition_has_outside_target_effect"]
            )

    def test_rejects_dimension_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "baseline.ppm", bytes(target()))
            write_ppm(root / "probe.ppm", bytes(target()))
            (root / "lighting.ppm").write_bytes(b"P6\n2 2\n255\n" + bytes(12))
            result = compare(
                root / "baseline.ppm", root / "probe.ppm", root / "lighting.ppm"
            )
            self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
