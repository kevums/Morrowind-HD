import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp860-camera-tracking-path-cache.patch"


class CameraTrackingPathCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_per_frame_parental_path_list_allocation_is_removed(self) -> None:
        self.assertIn("-        osg::NodePathList nodepaths", self.patch)
        self.assertIn("osg::NodePath mTrackingNodePath;", self.patch)
        self.assertIn("osg::computeLocalToWorld(mTrackingNodePath)", self.patch)
        self.assertIn("refreshTrackingNodePath();", self.patch)

    def test_cached_path_follows_the_same_first_parent_chain(self) -> None:
        self.assertIn("node->getParent(0)", self.patch)
        self.assertIn(
            "std::reverse(mTrackingNodePath.begin(), mTrackingNodePath.end())",
            self.patch,
        )

    def test_remaining_camera_failure_is_staged_and_rethrown(self) -> None:
        self.assertIn("OPENMW_PS3_CAMERA_BAD_ALLOC schema=1 stage=%s", self.patch)
        self.assertIn("throw;", self.patch)
        for stage in ("queued_mode", "view_change", "crosshair", "focal_point", "position"):
            self.assertIn(stage, self.patch)


if __name__ == "__main__":
    unittest.main()
