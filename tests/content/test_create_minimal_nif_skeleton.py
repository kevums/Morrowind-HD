from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import create_minimal_nif_skeleton as skeleton  # noqa: E402


class CreateMinimalNifSkeletonTest(unittest.TestCase):
    def test_geometry_free_bip01_root_is_exact(self) -> None:
        data = skeleton.build_minimal_nif_skeleton()
        parsed = skeleton.parse_minimal_nif_skeleton(data)
        self.assertEqual(parsed.version, 0x04000002)
        self.assertEqual(parsed.records, 1)
        self.assertEqual(parsed.record_type, "NiNode")
        self.assertEqual(parsed.root_name, "Bip01")
        self.assertEqual(parsed.roots, (0,))
        self.assertNotIn(b"NiTriShape", data)
        self.assertEqual(len(data), 165)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "70e63273a67554e901106f93de2b1eaffdb920942ccc8f094be914ac85057883",
        )

    def test_parser_rejects_truncation_and_body_drift(self) -> None:
        data = skeleton.build_minimal_nif_skeleton()
        with self.assertRaisesRegex(ValueError, "root table"):
            skeleton.parse_minimal_nif_skeleton(data[:-1])
        damaged = bytearray(data)
        damaged[len(skeleton.HEADER)] = 0
        with self.assertRaisesRegex(ValueError, "does not match"):
            skeleton.parse_minimal_nif_skeleton(bytes(damaged))


if __name__ == "__main__":
    unittest.main()
