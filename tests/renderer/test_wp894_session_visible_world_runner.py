from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp894SessionVisibleWorldRunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.automation = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.stage_tool = (
            ROOT / "tools/stage_session_visible_world_wp894.py"
        ).read_text(encoding="utf-8")
        cls.base_runner = (
            ROOT / "scripts/run-game-shell-rpcs3-wp705.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.presentation_runner = (
            ROOT / "scripts/run-native-world-presentation-rpcs3-wp795.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.runner = (
            ROOT / "scripts/run-session-visible-world-rpcs3-wp894.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_one_binary_selects_only_the_diagnostic_session_layer(self) -> None:
        self.assertIn("wp894-single-player.enabled", self.automation)
        self.assertIn("target_session=%s", self.automation)
        self.assertIn('"single_player" : "tes3mp"', self.automation)
        self.assertIn("!automateSinglePlayer", self.automation)
        self.assertIn("retain OFF", self.automation)

    def test_stage_pair_differs_only_by_the_startup_sentinel(self) -> None:
        self.assertIn("SOURCE_EBOOT_SHA256", self.stage_tool)
        self.assertIn('for mode in ("single-player", "tes3mp")', self.stage_tool)
        self.assertIn('shutil.copy2(eboot, stage / "USRDIR/EBOOT.BIN")', self.stage_tool)
        self.assertIn("single_without_sentinel != tes3mp_entries", self.stage_tool)
        self.assertIn('"physical_hardware_target": False', self.stage_tool)
        self.assertIn('"generated_content_only": True', self.stage_tool)

    def test_strict_base_runner_handles_both_session_boundaries(self) -> None:
        self.assertIn("[ValidateSet('Tes3mp', 'SinglePlayer')]", self.base_runner)
        self.assertIn("function Test-SinglePlayerMarker", self.base_runner)
        self.assertIn("session_mode=0", self.base_runner)
        self.assertIn("selected=0*ready=1*active=0*config=skipped", self.base_runner)
        self.assertIn("*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET*", self.base_runner)
        self.assertIn("expected_session_mode = $ExpectedSessionMode", self.base_runner)
        self.assertIn("'-ExpectedSessionMode', $ExpectedSessionMode", self.presentation_runner)

    def test_wp894_requires_engine_presentation_and_the_expected_layer(self) -> None:
        self.assertIn("run-native-world-presentation-rpcs3-wp795.ps1", self.runner)
        for gate in (
            "automation_target_observed",
            "session_handoff_observed",
            "session_shell_observed",
            "single_player_skipped_network",
            "session_layer_observed",
            "wp894_gate_passed",
        ):
            self.assertIn(gate, self.runner)
        self.assertIn("[bool]$result.native_world_presented", self.runner)
        self.assertIn("$result.passed = $gatePassed", self.runner)


if __name__ == "__main__":
    unittest.main()
