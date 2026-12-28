from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1175-ps3-owned-main-menu-focus.patch"
APPLIER = ROOT / "scripts/apply-openmw-owned-main-menu-focus-wp1175.sh"
PACKAGER = ROOT / "scripts/package-openmw-nativepack-wp1175.sh"
STAGER = ROOT / "scripts/stage-owned-main-menu-focus-rpcs3-wp1175.ps1"


class OwnedMainMenuFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_ps3_owns_focus_id_instead_of_reading_mygui_stale_focus(self):
        self.assertIn('mPs3ControllerFocus = "newgame"', self.patch)
        self.assertIn("visible[i].first == mPs3ControllerFocus", self.patch)
        self.assertIn("mPs3ControllerFocus = visible[next].first", self.patch)
        self.assertIn("-            MyGUI::Widget* current", self.patch)

    def test_in_game_seed_is_return_and_title_seed_is_load(self):
        self.assertIn('mPs3ControllerFocus = "return"', self.patch)
        self.assertIn('mButtons["loadgame"]->getVisible()', self.patch)
        self.assertIn("phase=focus_seed name=", self.patch)

    def test_focus_state_is_ps3_only(self):
        self.assertGreaterEqual(self.patch.count("#ifdef __PSL1GHT__"), 1)

    def test_applier_is_idempotent(self):
        self.assertIn("apply --reverse --check", self.applier)
        self.assertIn("apply --check", self.applier)

    def test_packager_pins_owned_focus_image(self):
        self.assertIn("d3e5966e264de506", self.packager)
        self.assertIn('"2806e0"', self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)

    def test_stager_records_owned_focus_without_hardware_claim(self):
        self.assertIn("31f3c1af4c4a0e17", self.stager)
        self.assertIn("mygui_key_focus_is_navigation_source = $false", self.stager)
        self.assertIn("physical_ps3_evidence = $false", self.stager)


if __name__ == "__main__":
    unittest.main()
