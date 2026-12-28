from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp879-ps3-npc-rebuild-substages.patch"


class Ps3NpcRebuildSubstageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_telemetry_is_ps3_only_and_allocation_light(self) -> None:
        helper = self.patch.index("void reportPs3NpcRebuildMemory")
        guard = self.patch.rfind("#if defined(__PSL1GHT__)", 0, helper)
        fallback = self.patch.index("#else", helper)
        self.assertLess(guard, helper)
        self.assertLess(helper, fallback)
        self.assertIn("lv2syscall1(352", self.patch)
        self.assertIn("std::printf", self.patch)
        self.assertNotIn("Log(Debug::Info)", self.patch)

    def test_scope_limits_samples_to_an_actual_view_change(self) -> None:
        early_return = self.patch.index("if (mViewMode == viewMode)") if "if (mViewMode == viewMode)" in self.patch else -1
        scope = self.patch.index("Ps3NpcRebuildTelemetryScope rebuildTelemetryScope;")
        rebuild = self.patch.index("rebuild();", scope)
        self.assertGreater(scope, early_return)
        self.assertLess(scope, rebuild)
        self.assertIn("~Ps3NpcRebuildTelemetryScope()", self.patch)

    def test_throw_boundaries_cover_the_rebuild_path(self) -> None:
        stages = [
            "stage=%s",
            "rebuild_begin",
            "scabbard_reset",
            "holstered_shield_reset",
            "update_npc_base_begin",
            "anim_sources_cleared",
            "parts_removed",
            "head_hair_paths_ready",
            "vampire_head_before",
            "vampire_head_ready",
            "default_skeleton_path_before",
            "default_skeleton_path_ready",
            "custom_model_path_ready",
            "object_root_before",
            "object_root_ready",
            "update_parts_before",
            "update_parts_ready",
            "base_anim_source_before",
            "base_anim_source_ready",
            "default_anim_source_before",
            "default_anim_source_ready",
            "weapon_time_before",
            "weapon_time_ready",
            "force_state_update_before",
            "force_state_update_ready",
            "view_change_rebuild_returned",
        ]
        for stage in stages:
            self.assertIn(stage, self.patch)

        boundaries = [
            ("vampire_head_before", "vampire_head_ready"),
            ("default_skeleton_path_before", "default_skeleton_path_ready"),
            ("object_root_before", "object_root_ready"),
            ("update_parts_before", "update_parts_ready"),
            ("base_anim_source_before", "base_anim_source_ready"),
            ("default_anim_source_before", "default_anim_source_ready"),
            ("weapon_time_before", "weapon_time_ready"),
            ("force_state_update_before", "force_state_update_ready"),
        ]
        for before, ready in boundaries:
            self.assertLess(self.patch.index(before), self.patch.index(ready))


if __name__ == "__main__":
    unittest.main()
