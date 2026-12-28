import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class NativeMenuBootContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime_hpp = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.hpp"
        ).read_text(encoding="utf-8")
        cls.runtime_cpp = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.display_cpp = (
            ROOT / "platform/ps3/frontend/Ps3CpuDisplay.cpp"
        ).read_text(encoding="utf-8")
        cls.shell = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")

    def test_headless_entry_point_is_first_class_and_legacy_selector_remains(self):
        self.assertIn("initializeNativeBootProfile()", self.runtime_hpp)
        self.assertIn("runNativePreGame()", self.runtime_hpp)
        self.assertLess(
            self.runtime_cpp.index("initializeNativeBootProfile()"),
            self.runtime_cpp.index("runNativePreGame()"),
        )

    def test_headless_boot_loads_preferences_but_forces_safe_sp_ds3_start(self):
        headless = self.runtime_cpp[
            self.runtime_cpp.index("initializeNativeBootProfile()") :
            self.runtime_cpp.index("runNativePreGame()")
        ]
        for token in (
            "result.load = savedata.load()",
            "decodePreGameSelection(",
            "savedSelection.sessionMode = SessionMode::SinglePlayer",
            "effectiveSelection.profile = InputProfile::DualShock3",
            "display.present()",
            "display.releaseRsxContext()",
            "selector_presented=0",
            "initial_black_presented=1",
        ):
            self.assertIn(token, headless)
        self.assertNotIn("pad.poll()", headless)

    def test_game_shell_uses_only_headless_boot_before_openmw(self):
        begin = self.shell[
            self.shell.index("    bool begin()") :
            self.shell.index("    void end(int result)")
        ]
        self.assertIn("Frontend::initializeNativeBootProfile()", begin)
        self.assertNotIn("Frontend::runNativePreGame()", begin)
        self.assertIn("!preGame.legacySelectorPresented", begin)
        self.assertIn("preGame.displayPresented", begin)
        self.assertIn("pregame=0 boot_profile=headless selector_presented=0", begin)
        self.assertIn("initial_black_presented=1", begin)

    def test_stale_saved_multiplayer_choice_cannot_start_before_main_menu(self):
        headless = self.runtime_cpp[
            self.runtime_cpp.index("initializeNativeBootProfile()") :
            self.runtime_cpp.index("runNativePreGame()")
        ]
        assignment = headless.index(
            "savedSelection.sessionMode = SessionMode::SinglePlayer"
        )
        publication = headless.index("result.selection = savedSelection")
        self.assertLess(assignment, publication)

    def test_sdoj_scanout_transition_is_applied_before_buffer_registration(self):
        idle = self.display_cpp.index("waitForIdle();")
        configure = self.display_cpp.index("videoConfigure(", idle)
        confirm = self.display_cpp.index("videoGetState(", configure)
        register = self.display_cpp.index("gcmSetDisplayBuffer(", confirm)
        self.assertLess(idle, configure)
        self.assertLess(configure, confirm)
        self.assertLess(confirm, register)
        self.assertNotIn('fail("video_confirm"', self.display_cpp[confirm:register])
        self.assertIn(
            "mVideoConfirmationAccepted = true",
            self.display_cpp[confirm:register],
        )

    def test_scanout_ownership_frame_is_black_not_legacy_blue(self):
        self.assertIn(
            "frameBytes / sizeof(std::uint32_t), 0x00000000U",
            self.display_cpp,
        )
        self.assertNotIn(
            "frameBytes / sizeof(std::uint32_t), 0x000000ffU",
            self.display_cpp,
        )


if __name__ == "__main__":
    unittest.main()
