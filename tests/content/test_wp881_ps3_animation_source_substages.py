from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp881-ps3-animation-source-substages.patch"


class Ps3AnimationSourceSubstageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_memory_helper_is_ps3_only_and_opt_in(self) -> None:
        helper = self.patch.index("void reportPs3AnimSourceMemory")
        guard = self.patch.rfind("#if defined(__PSL1GHT__)", 0, helper)
        self.assertGreaterEqual(guard, 0)
        self.assertIn("if (!active)", self.patch[helper:])
        self.assertIn("lv2syscall1(352", self.patch)
        self.assertNotIn("Log(Debug::Info)", self.patch)

    def test_only_view_change_base_source_opts_in(self) -> None:
        self.assertIn("bool reportBaseAnimSourceSubstages = false;", self.patch)
        self.assertIn("= sPs3NpcRebuildTelemetryActive;", self.patch)
        self.assertIn(
            "addAnimSource(base, smodel, reportBaseAnimSourceSubstages);",
            self.patch,
        )
        self.assertIn("bool reportPs3Substages = false", self.patch)

    def test_keyframe_and_instance_boundaries_are_distinct(self) -> None:
        for before, ready in (
            ("anim_source_alloc_before", "anim_source_alloc_ready"),
            ("keyframe_get_before", "keyframe_get_ready"),
            ("controller_clones_before", "controller_clones_ready"),
            ("group_index_before", "group_index_ready"),
            ("controller_sources_before", "controller_sources_ready"),
            ("accumulation_before", "accumulation_ready"),
            ("blend_rules_before", "blend_rules_ready"),
        ):
            self.assertIn(before, self.patch)
            self.assertIn(ready, self.patch)
            self.assertLess(self.patch.index(before), self.patch.index(ready))


if __name__ == "__main__":
    unittest.main()
