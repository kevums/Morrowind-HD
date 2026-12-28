import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "tools" / "analyze_ps3_stereo_ppm.py"
SPEC = importlib.util.spec_from_file_location("stereo_ppm", MODULE_PATH)
STEREO_PPM = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(STEREO_PPM)


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


class StereoPpmAnalysisTest(unittest.TestCase):
    def analyze(self, pixels: bytes) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frame.ppm"
            write_ppm(path, 8, 2, pixels)
            return STEREO_PPM.analyze(
                path, 8, 2, 2, 0.75, 0.1, 1, 0.5
            )

    def test_accepts_two_diverse_distinct_eyes(self) -> None:
        left_row = bytes((200, 20, 20, 40, 50, 60, 10, 20, 30, 40, 50, 60))
        right_row = bytes((200, 20, 20, 100, 110, 120, 70, 80, 90, 100, 110, 120))
        result = self.analyze((left_row + right_row) * 2)
        self.assertTrue(result["passed"])
        self.assertTrue(result["fixed_ui_correspondence_passed"])
        self.assertEqual(result["matching_fixed_ui_candidate_pixels"], 1)

    def test_rejects_blank_right_eye(self) -> None:
        left_row = bytes((10, 20, 30, 40, 50, 60, 10, 20, 30, 40, 50, 60))
        right_row = bytes((23, 40, 40) * 4)
        result = self.analyze((left_row + right_row) * 2)
        self.assertFalse(result["right_eye_image_passed"])
        self.assertFalse(result["fixed_ui_correspondence_passed"])
        self.assertFalse(result["passed"])

    def test_rejects_identical_eye_images(self) -> None:
        row = bytes((200, 20, 20, 40, 50, 60, 10, 20, 30, 40, 50, 60))
        result = self.analyze((row + row) * 2)
        self.assertFalse(result["stereo_disparity_passed"])
        self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
