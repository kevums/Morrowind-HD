from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import create_minimal_dds_white as white_dds  # noqa: E402


class CreateMinimalDdsWhiteTest(unittest.TestCase):
    def test_exact_license_clean_texture(self) -> None:
        data = white_dds.build_minimal_dds_white()
        parsed = white_dds.parse_minimal_dds_white(data)
        self.assertEqual(len(data), 144)
        self.assertEqual(parsed.width, 2)
        self.assertEqual(parsed.height, 2)
        self.assertEqual(parsed.bits_per_pixel, 32)
        self.assertEqual(parsed.pixels, b"\xff" * 16)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "39c4e60fad6ec9227d7e7ca0230753e21eb74e2aa01c6a4bc170ea4bf8834267",
        )

    def test_parser_rejects_layout_drift(self) -> None:
        data = bytearray(white_dds.build_minimal_dds_white())
        data[-1] = 0
        with self.assertRaisesRegex(ValueError, "drifted"):
            white_dds.parse_minimal_dds_white(bytes(data))


if __name__ == "__main__":
    unittest.main()
