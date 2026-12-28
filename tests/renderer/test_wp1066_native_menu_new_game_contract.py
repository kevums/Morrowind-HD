import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class NativeMenuNewGameContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_runner = (
            ROOT / "scripts/run-game-shell-rpcs3-wp705.ps1"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-native-menu-new-game-rpcs3-wp1066.ps1"
        ).read_text(encoding="utf-8")

    def test_base_runner_waits_for_required_gameplay_boundary(self):
        self.assertIn("[switch] $RequireNewGameStart", self.base_runner)
        self.assertIn("$requiredGameplayBoundaryObserved", self.base_runner)
        self.assertIn("$liveNewGameStartObserved", self.base_runner)
        self.assertIn("$liveCellActivationObserved", self.base_runner)
        self.assertGreaterEqual(
            self.base_runner.count("$requiredGameplayBoundaryObserved"), 2
        )

    def test_native_menu_runner_requires_real_menu_configuration(self):
        for token in (
            "$stage.work_package -eq 'WP-1065'",
            "$stage.explicit_session_selector -eq 'native-main-menu'",
            "openmw_new_game_automatic",
            "skip-menu=false",
            "new-game=false",
            "$configText -notmatch '(?m)^start='",
        ):
            self.assertIn(token, self.runner)

    def test_new_game_and_cell_activation_are_observation_requirements(self):
        invocation = self.runner[
            self.runner.index("$arguments = @(") :
            self.runner.index("if ($UsePpuInterpreter)")
        ]
        self.assertIn("'-RequireNewGameStart'", invocation)
        self.assertIn("'-RequireCellActivation'", invocation)
        self.assertIn("'-RequireEngineLoop'", invocation)

    def test_gate_rejects_automatic_or_forced_shipwreck_routes(self):
        for token in (
            "$legacyAutomationCount -eq 0",
            "$newGameCount -eq 1",
            "$interiorChangeCount -gt 0",
            "$newGameFailedCount -eq 0",
            "$forcedShipwreckCount -eq 0",
            "[bool]$MenuInputVisuallyObserved",
            "wp1066_character_creation_completion_claimed = $false",
            "physical_ps3_evidence = $false",
        ):
            self.assertIn(token, self.runner)

    def test_recoverable_allocation_retry_requires_rendered_native_world(self):
        for token in (
            "$loadedCells -contains 'Imperial Prison Ship'",
            "$nativeWorldDraws -gt 0",
            "$nativeWorldGeometryUploads -gt 0",
            "wp1066_cell_enomem_recovered_after_native_world",
            "wp1066_nonrecoverable_fatal_count",
            "$result.engine_loop_observed = $engineLoopEvidence",
            "$result.cell_activation_observed = $engineGate -and $menuNewGameGate",
        ):
            self.assertIn(token, self.runner)

    def test_timestamped_openmw_new_game_log_is_accepted(self):
        self.assertIn(
            "(?m)^.*Starting a new game\\s*$", self.runner
        )


if __name__ == "__main__":
    unittest.main()
