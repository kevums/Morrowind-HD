import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class Wp1052CanonicalNewGameContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = (ROOT / "tools/stage_owned_goty_canonical_new_game_wp1052.py").read_text()
        cls.runner = (ROOT / "scripts/run-owned-goty-canonical-new-game-rpcs3-wp1052.ps1").read_text()
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text()

    def test_stage_removes_forced_cell_and_uses_normal_new_game(self):
        self.assertIn('if not line.startswith(("start=", "skip-menu=", "new-game="))', self.stage)
        self.assertIn('"skip-menu=true"', self.stage)
        self.assertIn('"new-game=true"', self.stage)
        self.assertIn('"forced_start_cell_present": False', self.stage)
        self.assertIn('"network_layer_expected": False', self.stage)

    def test_stage_keeps_only_minimal_diagnostic_contract(self):
        for sentinel in (
            "wp800-native-world-readback.enabled",
            "wp810-content-memory.enabled",
            "wp894-single-player.enabled",
            "wp954-direct-defaults.enabled",
            "wp957-graphics-quality.enabled",
        ):
            self.assertIn(sentinel, self.stage)
        self.assertIn("removed_sentinels = sorted(source_sentinels - KEEP_SENTINELS)", self.stage)

    def test_runner_refuses_forced_shipwreck_as_canonical_result(self):
        self.assertIn("Loading cell Unknown Shipwreck, Cabin", self.runner)
        self.assertIn("-not $forcedShipwreckObserved", self.runner)
        self.assertIn("wp1052_character_creation_completion_claimed = $false", self.runner)
        self.assertIn("wp1052_title_menu_claimed = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)

    def test_canonical_readback_waits_past_the_initial_fade(self):
        self.assertIn("CanonicalNewGameReadbackDelayFrames = 120", self.rsx)
        self.assertIn("mCanonicalNewGameFirstWorldFrame", self.rsx)
        self.assertIn("OPENMW_PS3_WP1052_CANONICAL_READBACK", self.rsx)
        self.assertIn("&& !mCanonicalNewGameReadbackRequested", self.rsx)


if __name__ == "__main__":
    unittest.main()
