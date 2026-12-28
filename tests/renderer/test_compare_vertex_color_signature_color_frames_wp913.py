from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_vertex_color_signature_color_frames_wp913 import compare


def write_ppm(path: Path, pixels: bytes) -> None:
    path.write_bytes(b"P6\n2 2\n255\n" + pixels)


class Wp913VertexColorSignatureColorComparisonTest(unittest.TestCase):
    def test_accepts_byte_identical_frames(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pixels = b"\xff\x00\xff" * 4
            write_ppm(root / "vertex.ppm", pixels)
            write_ppm(root / "signature.ppm", pixels)
            result = compare(root / "vertex.ppm", root / "signature.ppm")
            self.assertTrue(result["passed"])
            self.assertEqual(result["differing_pixels"], 0)
            self.assertTrue(result["worldlit_input_layout_and_binding_cleared"])
            self.assertTrue(result["complete_frame_match"])
            self.assertFalse(result["signature_output_side_effect_open"])
            self.assertFalse(result["production_worldlit_lighting_cleared"])
            self.assertFalse(result["physical_ps3_evidence"])

    def test_rejects_one_pixel_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_ppm(root / "vertex.ppm", b"\xff\x00\xff" * 4)
            write_ppm(
                root / "signature.ppm",
                b"\x00\x00\x00" + b"\xff\x00\xff" * 3,
            )
            result = compare(root / "vertex.ppm", root / "signature.ppm")
            self.assertFalse(result["passed"])
            self.assertEqual(result["differing_pixels"], 1)

    def test_accepts_identical_target_and_keeps_outside_side_effect_open(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 10
            height = 10
            vertex = bytearray(width * height * 3)
            signature = bytearray(vertex)
            for y in range(3, 7):
                for x in range(3, 7):
                    offset = (y * width + x) * 3
                    vertex[offset : offset + 3] = b"\xff\x00\xff"
                    signature[offset : offset + 3] = b"\xff\x00\xff"
            signature[0:3] = b"\xff\x00\xff"
            (root / "vertex.ppm").write_bytes(
                f"P6\n{width} {height}\n255\n".encode() + vertex
            )
            (root / "signature.ppm").write_bytes(
                f"P6\n{width} {height}\n255\n".encode() + signature
            )
            result = compare(root / "vertex.ppm", root / "signature.ppm")
            self.assertTrue(result["passed"])
            self.assertTrue(result["worldlit_input_layout_and_binding_cleared"])
            self.assertFalse(result["complete_frame_match"])
            self.assertTrue(result["signature_output_side_effect_open"])
            self.assertEqual(result["diagnostic_target_differing_pixels"], 0)
            self.assertEqual(result["outside_diagnostic_target_differing_pixels"], 1)


if __name__ == "__main__":
    unittest.main()
