from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.verify_sustained_exterior_actor_frames_wp1051 import (
    CAPTURE_EPOCHS,
    EXPECTED_EPOCHS,
    verify_evidence,
)


def write_pair(root: Path, epoch: int, actor: bool = True) -> None:
    width = 160
    height = 120
    absent = bytearray([10 + epoch] * width * height * 3)
    present = bytearray([11 + epoch] * width * height * 3)
    if actor:
        left = 58 + epoch
        for y in range(58, 118):
            for x in range(left, left + 30):
                offset = (y * width + x) * 3
                present[offset : offset + 3] = bytes(
                    (130 + epoch, 95 + epoch, 65 + epoch)
                )
    header = f"P6\n{width} {height}\n255\n".encode()
    (root / f"guest-sustained-actor-epoch-{epoch}-present.ppm").write_bytes(
        header + present
    )
    (root / f"guest-sustained-actor-epoch-{epoch}-absent.ppm").write_bytes(
        header + absent
    )


class Wp1051SustainedExteriorActorFramesTest(unittest.TestCase):
    def test_accepts_first_and_last_distinct_actor_pairs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for epoch in CAPTURE_EPOCHS:
                write_pair(root, epoch)
            result = verify_evidence(root)
            self.assertTrue(result["passed"])
            self.assertEqual(result["verified_epochs"], EXPECTED_EPOCHS)
            self.assertEqual(result["capture_epochs"], [1, 6])
            self.assertGreaterEqual(result["distinct_present_frames"], 2)

    def test_rejects_one_missing_pair(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_pair(root, CAPTURE_EPOCHS[0])
            result = verify_evidence(root)
            self.assertFalse(result["passed"])
            self.assertTrue(result["epochs"][-1]["missing_present"])

    def test_rejects_one_pair_without_actor_pixels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for epoch in CAPTURE_EPOCHS:
                write_pair(root, epoch, actor=epoch != 6)
            result = verify_evidence(root)
            self.assertFalse(result["passed"])
            self.assertFalse(result["epochs"][1]["passed"])

    def test_accepts_dominant_actor_component_with_sparse_tearing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for epoch in CAPTURE_EPOCHS:
                write_pair(root, epoch)
                present_path = root / (
                    f"guest-sustained-actor-epoch-{epoch}-present.ppm"
                )
                data = bytearray(present_path.read_bytes())
                header_end = data.index(b"\n255\n") + len(b"\n255\n")
                width = 160
                for y in (8, 9):
                    for x in range(150):
                        offset = header_end + (y * width + x) * 3
                        data[offset : offset + 3] = bytes((220, 200, 180))
                present_path.write_bytes(data)
            result = verify_evidence(root)
            self.assertTrue(result["passed"])
            for epoch in result["epochs"]:
                self.assertFalse(epoch["wp1050_base_verifier_passed"])
                self.assertTrue(epoch["wp1051_coherent_component_passed"])
                self.assertEqual(
                    epoch["classification"],
                    "ordinary_exterior_actor_visible_with_sparse_readback_tearing",
                )


if __name__ == "__main__":
    unittest.main()
