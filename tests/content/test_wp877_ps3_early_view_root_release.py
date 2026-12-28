from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp877-ps3-early-view-root-release.patch"


class Ps3EarlyViewRootReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_old_view_nodes_are_released_before_rebuild_allocates(self) -> None:
        release = self.patch.index("releaseObjectRootForViewChange();")
        old_parts = self.patch.index("stage=old_parts_releasing")
        self.assertLess(release, old_parts)
        for cleanup in (
            "mObjectRoot = nullptr;",
            "mSkeleton = nullptr;",
            "mNodeMap.clear();",
            "mActiveControllers.clear();",
            "mAccumRoot = nullptr;",
            "mAccumCtrl = nullptr;",
        ):
            self.assertIn(cleanup, self.patch)

    def test_previous_root_state_set_is_transferred_to_the_replacement(self) -> None:
        self.assertIn("mPs3PendingObjectRootStateSet = mObjectRoot->getStateSet()", self.patch)
        self.assertIn("previousStateset = mPs3PendingObjectRootStateSet", self.patch)
        self.assertIn("mPs3PendingObjectRootStateSet = nullptr", self.patch)

    def test_early_release_is_ps3_only(self) -> None:
        release = self.patch.index("releaseObjectRootForViewChange();")
        guard = self.patch.rfind("#if defined(__PSL1GHT__)", 0, release)
        end_guard = self.patch.index("#endif", release)
        self.assertLess(guard, release)
        self.assertLess(release, end_guard)


if __name__ == "__main__":
    unittest.main()
