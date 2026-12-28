from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.compare_vertex_color_signature_input_color_frames_wp914 import compare


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class Wp914VertexSignatureInputColorComparisonTest(unittest.TestCase):
    def test_identifies_removed_signature_output_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 10
            height = 10
            vertex = bytearray(width * height * 3)
            for y in range(3, 7):
                for x in range(3, 7):
                    vertex[(y * width + x) * 3 : (y * width + x) * 3 + 3] = (
                        b"\xff\x00\xff"
                    )
            signature = bytearray(vertex)
            signature[0:3] = b"\xff\x00\xff"
            write_ppm(root / "wp912.ppm", width, height, bytes(vertex))
            write_ppm(root / "wp913.ppm", width, height, bytes(signature))
            write_ppm(root / "wp914.ppm", width, height, bytes(vertex))
            result = compare(
                root / "wp912.ppm", root / "wp913.ppm", root / "wp914.ppm"
            )
            self.assertTrue(result["passed"])
            self.assertTrue(result["minimal_output_matches_compact_vertex_color"])
            self.assertTrue(
                result["complete_worldlit_output_signature_side_effect_removed"]
            )
            self.assertEqual(
                result["classification"],
                "minimal_output_removes_signature_side_effect",
            )
            self.assertFalse(result["physical_ps3_evidence"])

    def test_accepts_retained_input_target_with_new_outside_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 10
            height = 10
            vertex = bytearray(width * height * 3)
            for y in range(3, 7):
                for x in range(3, 7):
                    vertex[(y * width + x) * 3 : (y * width + x) * 3 + 3] = (
                        b"\xff\x00\xff"
                    )
            signature = bytearray(vertex)
            input_color = bytearray(vertex)
            input_color[0:3] = b"\x10\x20\x30"
            write_ppm(root / "wp912.ppm", width, height, bytes(vertex))
            write_ppm(root / "wp913.ppm", width, height, bytes(signature))
            write_ppm(root / "wp914.ppm", width, height, bytes(input_color))
            result = compare(
                root / "wp912.ppm", root / "wp913.ppm", root / "wp914.ppm"
            )
            self.assertTrue(result["passed"])
            self.assertTrue(result["worldlit_input_layout_and_binding_retained"])
            self.assertFalse(result["minimal_output_matches_compact_vertex_color"])
            self.assertEqual(
                result["classification"],
                "worldlit_input_retained_minimal_output_side_effect_open",
            )

    def test_rejects_target_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            width = 10
            height = 10
            vertex = bytearray(width * height * 3)
            offset = (5 * width + 5) * 3
            vertex[offset : offset + 3] = b"\xff\x00\xff"
            input_color = bytearray(vertex)
            input_color[offset : offset + 3] = b"\x00\x00\x00"
            write_ppm(root / "wp912.ppm", width, height, bytes(vertex))
            write_ppm(root / "wp913.ppm", width, height, bytes(vertex))
            write_ppm(root / "wp914.ppm", width, height, bytes(input_color))
            result = compare(
                root / "wp912.ppm", root / "wp913.ppm", root / "wp914.ppm"
            )
            self.assertFalse(result["passed"])
            self.assertEqual(result["classification"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
