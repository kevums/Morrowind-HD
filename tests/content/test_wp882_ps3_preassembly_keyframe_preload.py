from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp882-ps3-preassembly-keyframe-preload.patch"


class Ps3PreassemblyKeyframePreloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_preload_is_limited_to_an_active_ps3_view_change(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn(
            "if (sPs3NpcRebuildTelemetryActive && !base.empty())",
            self.patch,
        )

    def test_keyframes_load_before_replacement_root_and_parts(self) -> None:
        preload = self.patch.index("getKeyframeManager()->get(kfname)")
        root = self.patch.index('reportPs3NpcRebuildMemory("object_root_before")')
        parts_context = self.patch.index('reportPs3NpcRebuildMemory("update_parts_ready")')
        self.assertLess(preload, root)
        self.assertLess(root, parts_context)
        self.assertIn("before the new skeleton and parts fragment", self.patch)

    def test_successful_preload_preserves_the_keyframe_cache(self) -> None:
        self.assertIn("ps3BaseKeyframesPreloaded = true;", self.patch)
        self.assertIn(
            "if (sPs3NpcRebuildTelemetryActive && !ps3BaseKeyframesPreloaded)",
            self.patch,
        )
        self.assertIn("base_keyframes_preload_before", self.patch)
        self.assertIn("base_keyframes_preload_ready", self.patch)


if __name__ == "__main__":
    unittest.main()
