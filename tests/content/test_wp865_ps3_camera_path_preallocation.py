from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp865-ps3-camera-path-preallocation.patch"
)


class Wp865Ps3CameraPathPreallocationTest(unittest.TestCase):
    def test_path_storage_is_reserved_early_and_only_on_ps3(self) -> None:
        patch = PATCH.read_text(encoding="utf-8")
        self.assertIn("#if defined(__PSL1GHT__)", patch)
        self.assertIn("mTrackingNodePath.reserve(16);", patch)
        self.assertLess(
            patch.index("mTrackingNodePath.reserve(16);"),
            patch.index("mUpdateCallback = new UpdateRenderCameraCallback(this);"),
        )


if __name__ == "__main__":
    unittest.main()
