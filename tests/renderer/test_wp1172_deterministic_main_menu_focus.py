from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1172-ps3-deterministic-main-menu-focus.patch"
APPLIER = ROOT / "scripts/apply-openmw-deterministic-main-menu-focus-wp1172.sh"
PACKAGER = ROOT / "scripts/package-openmw-nativepack-wp1172.sh"
STAGER = ROOT / "scripts/stage-deterministic-main-menu-focus-rpcs3-wp1172.ps1"
RUNNER = ROOT / "scripts/run-native-menu-action-trace-rpcs3-wp1171.ps1"


class DeterministicMainMenuFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_ps3_navigation_uses_explicit_visible_order(self):
        self.assertIn("moveControllerFocus", self.patch)
        self.assertIn('"return", "newgame", "savegame", "loadgame"', self.patch)
        self.assertIn("it->second->getVisible()", self.patch)
        self.assertIn("phase=focus name=", self.patch)

    def test_ps3_dpad_does_not_use_synthetic_tab(self):
        self.assertIn("moveControllerFocus(-1)", self.patch)
        self.assertIn("moveControllerFocus(1)", self.patch)
        self.assertIn("#else", self.patch)
        self.assertIn("injectKeyPress(MyGUI::KeyCode::Tab", self.patch)

    def test_change_is_ps3_scoped(self):
        self.assertGreaterEqual(self.patch.count("#ifdef __PSL1GHT__"), 3)

    def test_applier_is_idempotent(self):
        self.assertIn("apply --reverse --check", self.applier)
        self.assertIn("apply --check", self.applier)

    def test_packager_pins_focus_image_and_excludes_tes3mp(self):
        self.assertIn("0dd5eeaa29d55199", self.packager)
        self.assertIn('"2806c8"', self.packager)
        self.assertIn("phase=focus name=", self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)

    def test_stager_and_runner_pin_focus_evidence(self):
        self.assertIn("e0c7f24d6803e444", self.stager)
        self.assertIn("synthetic_tab_navigation_on_ps3 = $false", self.stager)
        self.assertIn("menu_focus_observed", self.runner)
        self.assertIn("ExpectedEbootSha256", self.runner)


if __name__ == "__main__":
    unittest.main()
