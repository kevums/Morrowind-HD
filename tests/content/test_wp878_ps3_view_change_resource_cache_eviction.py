from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp878-ps3-view-change-resource-cache-eviction.patch"


class Ps3ViewChangeResourceCacheEvictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_cache_evicts_after_old_root_release_and_before_rebuild(self) -> None:
        release = self.patch.index("releaseObjectRootForViewChange();")
        clear = self.patch.index("mResourceSystem->clearCache();")
        old_parts = self.patch.index("mAmmunition.reset();")
        self.assertLess(release, clear)
        self.assertLess(clear, old_parts)

    def test_live_instances_are_explicitly_preserved(self) -> None:
        self.assertIn("Live world nodes retain their own references", self.patch)
        self.assertIn("stage=resource_cache_cleared", self.patch)

    def test_eviction_is_inside_the_existing_ps3_guard(self) -> None:
        clear = self.patch.index("mResourceSystem->clearCache();")
        guard = self.patch.rfind("#if defined(__PSL1GHT__)", 0, clear)
        end_guard = self.patch.index("#endif", clear)
        self.assertLess(guard, clear)
        self.assertLess(clear, end_guard)


if __name__ == "__main__":
    unittest.main()
