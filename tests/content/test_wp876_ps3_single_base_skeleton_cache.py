from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp876-ps3-single-base-skeleton-cache.patch"


class Ps3SingleBaseSkeletonCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_ps3_evicts_the_previous_clean_base_skeleton_before_loading_another(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn("cache.clear();", self.patch)
        self.assertIn("Other live instances retain their own references", self.patch)

    def test_third_person_rebuild_has_precise_markers_and_memory_telemetry(self) -> None:
        for marker in (
            "stage=begin mode=third_person",
            "stage=animation_ready mode=third_person",
            "stage=tracking_node_ready mode=third_person",
            "OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=old_parts_releasing",
            "OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=rebuild_complete",
            "OPENMW_PS3_CAMERA_MEMORY schema=1",
        ):
            self.assertIn(marker, self.patch)

    def test_desktop_cache_behavior_is_preserved(self) -> None:
        cache_clear = self.patch.index("cache.clear();")
        guard = self.patch.rfind("#if defined(__PSL1GHT__)", 0, cache_clear)
        end_guard = self.patch.index("#endif", cache_clear)
        self.assertLess(guard, cache_clear)
        self.assertLess(cache_clear, end_guard)


if __name__ == "__main__":
    unittest.main()
