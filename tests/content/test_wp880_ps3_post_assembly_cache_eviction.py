from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp880-ps3-post-assembly-cache-eviction.patch"


class Ps3PostAssemblyCacheEvictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_eviction_is_limited_to_the_view_change_rebuild(self) -> None:
        guard = self.patch.index("if (sPs3NpcRebuildTelemetryActive)")
        clear = self.patch.index("mResourceSystem->clearCache();")
        self.assertLess(guard, clear)
        self.assertIn("#if defined(__PSL1GHT__)", self.patch[:guard])

    def test_live_assembly_is_retained_before_template_eviction(self) -> None:
        assembled = self.patch.index('reportPs3NpcRebuildMemory("update_parts_ready")')
        clear = self.patch.index("mResourceSystem->clearCache();")
        anim = self.patch.index('reportPs3NpcRebuildMemory("base_anim_source_before")')
        self.assertLess(assembled, clear)
        self.assertLess(clear, anim)
        self.assertIn("live skeleton and body parts retain their instances", self.patch)

    def test_boundary_has_a_dedicated_marker_and_memory_sample(self) -> None:
        self.assertIn("stage=post_assembly_cache_cleared", self.patch)
        self.assertIn('reportPs3NpcRebuildMemory("post_assembly_cache_cleared")', self.patch)


if __name__ == "__main__":
    unittest.main()
