from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp895OwnedGotySessionVisibleWorldTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage_tool = (
            ROOT / "tools/stage_owned_goty_session_visible_world_wp895.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-session-visible-world-rpcs3-wp895.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.base_runner = (
            ROOT / "scripts/run-game-shell-rpcs3-wp705.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_pair_uses_one_exact_shared_eboot(self) -> None:
        self.assertIn("SHARED_EBOOT_SHA256", self.stage_tool)
        self.assertIn('for mode in ("single-player", "tes3mp")', self.stage_tool)
        self.assertIn('shutil.copy2(eboot, stage / "USRDIR/EBOOT.BIN")', self.stage_tool)
        self.assertIn('"shared_session_eboot": True', self.stage_tool)
        self.assertIn("single_manifest != tes3mp_manifest", self.stage_tool)

    def test_owner_content_stays_out_of_payload_and_distribution(self) -> None:
        self.assertIn('"owner_content_linked_not_copied": True', self.stage_tool)
        self.assertIn('"owner_source_paths_included": False', self.stage_tool)
        self.assertIn('"payload_manifests_exclude_game_content": True', self.stage_tool)
        self.assertIn('"distributable": False', self.stage_tool)
        self.assertIn('"physical_hardware_target": False', self.stage_tool)

    def test_vanilla_plus_absence_is_explicit(self) -> None:
        self.assertIn('"optional_vanilla_plus_stack_present": False', self.stage_tool)
        self.assertIn('"certified_vanilla_plus_profile": False', self.stage_tool)

    def test_runner_requires_owned_world_and_session_gates(self) -> None:
        self.assertIn("run-owned-goty-native-world-rpcs3-wp805.ps1", self.runner)
        self.assertIn("'-ExpectedSessionMode', $ExpectedSessionMode", self.runner)
        for gate in (
            "wp805_gate_passed",
            "owned_goty_all_masters_loaded",
            "synthetic_smoke_content_absent",
            "native_world_readback_passed",
            "native_world_presented",
            "cell_activation_observed",
            "session_layer_observed",
            "wp895_gate_passed",
        ):
            self.assertIn(gate, self.runner)

    def test_runner_distinguishes_network_session_behavior(self) -> None:
        self.assertIn("target_session={0} sentinel={1}", self.runner)
        self.assertIn("single_player_skipped_network", self.runner)
        self.assertIn("tes3mp_selected", self.runner)
        self.assertIn("OPENMW_PS3_TES3MP_GAME_SHELL_PACKET", self.runner)

    def test_native_world_marker_is_engine_loop_evidence_after_clean_exit(self) -> None:
        self.assertIn(
            "$processAliveAtObservation `\n        -or $nativeWorldActiveObserved",
            self.base_runner,
        )
        self.assertIn("$engineLoopEvidenceObserved", self.base_runner)


if __name__ == "__main__":
    unittest.main()
