from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import create_minimal_nif_triangle as triangle  # noqa: E402


class CreateMinimalNifTriangleTest(unittest.TestCase):
    def test_exact_license_clean_triangle(self) -> None:
        data = triangle.build_minimal_nif_triangle()
        self.assertEqual(len(data), 582)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "417d0fcc6e8ff1a0ac2b290aa1850d181164a168baba12edf10e4ec0c0da373d",
        )
        parsed = triangle.parse_minimal_nif_triangle(data)
        self.assertEqual(parsed.version, 0x04000002)
        self.assertEqual(parsed.records, 4)
        self.assertEqual(parsed.shape_name, "OpenMW PS3 Diagnostic Triangle")
        self.assertEqual(len(parsed.vertices), 3)
        self.assertEqual(parsed.uvs, ((0.0, 1.0), (1.0, 1.0), (0.5, 0.0)))
        self.assertEqual(parsed.indices, (0, 1, 2))
        self.assertEqual(parsed.texture_file, "openmw_ps3_triangle.dds")
        self.assertEqual(parsed.roots, (0,))
        self.assertIn(b"NiTriShape", data)
        self.assertIn(b"NiTriShapeData", data)
        self.assertIn(b"NiTexturingProperty", data)
        self.assertIn(b"NiSourceTexture", data)

    def test_parser_rejects_layout_drift(self) -> None:
        data = triangle.build_minimal_nif_triangle()
        with self.assertRaisesRegex(ValueError, "invalid|drifted"):
            triangle.parse_minimal_nif_triangle(data[:-1])
        damaged = bytearray(data)
        damaged[0:4] = b"BAD!"
        with self.assertRaisesRegex(ValueError, "header"):
            triangle.parse_minimal_nif_triangle(bytes(damaged))


if __name__ == "__main__":
    unittest.main()
