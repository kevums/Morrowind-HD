from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp932WorldlitCpuPatchedAmbientFloorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_worldlit_cpu_patched_ambient_floor_rpcs3_wp932.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-worldlit-cpu-patched-ambient-floor-rpcs3-wp932.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_epoch_owned_patch_is_bounded_synced_and_locally_verified(self) -> None:
        self.assertIn("patchFragmentConstant", self.backend)
        self.assertIn("fragmentConstantMatches", self.backend)
        self.assertIn("patchBytes > microcodeBytes - byteOffset", self.backend)
        self.assertIn('__asm__ volatile("sync"', self.backend)
        self.assertIn("variant.microcode, mWorldFragmentMicrocodeBytes", self.backend)

    def test_sentinel_keeps_known_triangle_and_forces_only_ambient_floor(self) -> None:
        sentinel = "wp932-single-player-world-diagnostic-cpu-patched-ambient-floor.enabled"
        self.assertIn(sentinel, self.bridge)
        self.assertIn(sentinel, self.backend)
        self.assertIn("DiagnosticAmbientFloor[4]", self.backend)
        self.assertIn("path=epoch_cpu_patch sync=1", self.backend)
        self.assertIn("local_readback=%u", self.backend)

    def test_stage_selects_production_fragment_and_excludes_ui_override(self) -> None:
        self.assertIn(
            "wp907.TRIANGLE_SENTINEL_PATH = CPU_PATCHED_AMBIENT_FLOOR_SENTINEL_PATH",
            self.stage,
        )
        self.assertIn('"fragment_constant_path": "epoch_cpu_patch"', self.stage)
        self.assertIn('"expected_production_fragment_color": "white"', self.stage)
        self.assertIn('"production_worldlit_fragment_selected": True', self.stage)
        self.assertIn('"ui_textured_fragment_required": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_runner_requires_white_exact_delta_and_patch_readback_trace(self) -> None:
        self.assertIn(
            "visible_with_cpu_patched_ambient_floor_fragment", self.runner
        )
        self.assertIn(
            "cpu_patched_ambient_floor_white_replaces_magenta_at_exact_triangle",
            self.runner,
        )
        self.assertIn("path=epoch_cpu_patch sync=1", self.runner)
        self.assertIn("local_readback=1", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)


if __name__ == "__main__":
    unittest.main()
