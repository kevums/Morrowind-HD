import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-native-menu-new-game-panorama-rpcs3-wp1179.ps1"
RUNNER = ROOT / "scripts/run-native-menu-new-game-panorama-rpcs3-wp1179.ps1"
REPORT = ROOT / "reports/renderer/wp1179-native-menu-new-game-panorama.json"
ADR = ROOT / "docs/adr/0324-prove-new-game-structure-bearing-seyda-neen.md"


class NativeMenuNewGamePanoramaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_repaired_current_menu_image_is_used(self) -> None:
        self.assertIn("stage-owned-main-menu-focus-rpcs3-wp1175.ps1", self.stager)
        for source in (self.stager, self.runner):
            self.assertIn(
                "563fc8c6afae7c558ff129e27651a7191bd02768660ebffee88623dd68de592d",
                source,
            )
        self.assertIn("cell_image_changed = $true", self.stager)
        self.assertIn("dock-departure waypoint", self.stager)

    def test_existing_controller_driven_canonical_route_is_enabled(self) -> None:
        for sentinel in (
            "wp961-door-activation.enabled",
            "wp1054-canonical-name-commit.enabled",
            "wp1055-canonical-race-traversal.enabled",
            "wp1059-canonical-race-selection.enabled",
            "wp1061-canonical-class-choice.enabled",
            "wp1090-populated-exterior.enabled",
            "wp1092-seyda-neen-panorama.enabled",
        ):
            self.assertIn(sentinel, self.stager)
        self.assertIn("host ViGEm dpad-up then A", self.stager)
        self.assertIn("diagnostic-generated SDL controller axes and buttons", self.stager)
        self.assertIn("vanilla dock-guard follow", self.stager)

    def test_runner_requires_authentic_new_game_and_panorama(self) -> None:
        self.assertIn("phase=click name=newgame", self.runner)
        self.assertIn("Loading cell Imperial Prison Ship", self.runner)
        self.assertIn("WP1092_SEYDA_NEEN_PANORAMA_READBACK_COMPLETE", self.runner)
        self.assertIn("maxResidents -ge 92", self.runner)
        self.assertIn("panorama-frame.ppm", self.runner)
        self.assertIn("WP1179_NEW_GAME_PANORAMA_ACTION", self.runner)

    def test_shortcuts_failures_and_physical_boundary_are_explicit(self) -> None:
        for source in (self.stager, self.runner):
            self.assertIn("direct_player_position_write", source)
            self.assertIn("direct_teleport", source)
            self.assertIn("engine_console_used", source)
            self.assertIn("physical_ps3_evidence", source)
            self.assertIn("hardware_test_requested", source)
        self.assertIn("Native UI packet rejected", self.runner)
        self.assertIn("RACE_TRAVERSAL_FAIL", self.runner)
        self.assertIn("CLASS_CHOICE_FAIL", self.runner)

    def test_cell_overlay_keeps_the_detour_on_controller_axes(self) -> None:
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp1179-ps3-canonical-dock-departure.patch"
        ).read_text(encoding="utf-8")
        self.assertIn("Ps3CanonicalRaceDockDepartureX", overlay)
        self.assertIn("sendPs3ControllerToward", overlay)
        self.assertIn("ordinary_controller_route=1", overlay)
        for forbidden in ("setPosition", "teleportPlayer", "console"):
            self.assertNotIn(forbidden, overlay)

    def test_autostart_uses_only_authentic_title_menu_input(self) -> None:
        helper = (ROOT / "scripts/wp1179-vgamepad-new-game-autostart.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("phase=focus_seed name=loadgame", helper)
        self.assertIn("device-settle-ms", helper)
        self.assertIn("confirm-pulse-ms", helper)
        self.assertIn("XUSB_GAMEPAD_DPAD_UP", helper)
        self.assertIn("XUSB_GAMEPAD_A", helper)
        for forbidden in ("setPosition", "teleportPlayer", "console"):
            self.assertNotIn(forbidden, helper)

    def test_report_preserves_the_physical_and_visual_boundaries(self) -> None:
        report = REPORT.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        for source in (report, adr):
            self.assertIn("RPCS3", source)
            self.assertIn("physical", source.lower())
            self.assertIn("sky", source.lower())
        self.assertIn('"buildings_visible": true', report)
        self.assertIn('"physical_ps3_evidence": false', report)
        self.assertIn('"hardware_test_requested": false', report)


if __name__ == "__main__":
    unittest.main()
