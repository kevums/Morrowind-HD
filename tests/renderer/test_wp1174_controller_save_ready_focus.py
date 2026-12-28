from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1174-controller-save-ready-focus.patch"
APPLIER = ROOT / "scripts/apply-openmw-controller-save-ready-focus-wp1174.sh"
PACKAGER = ROOT / "scripts/package-openmw-nativepack-wp1174.sh"
STAGER = ROOT / "scripts/stage-controller-save-ready-focus-rpcs3-wp1174.ps1"


class ControllerSaveReadyFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_in_game_layout_resets_to_return(self):
        self.assertIn("phase=focus_reset name=return", self.patch)
        self.assertIn("StateManager::State_Running", self.patch)
        self.assertIn("containsMode(MWGui::GM_MainMenu)", self.patch)

    def test_controller_save_focuses_ok_instead_of_edit(self):
        self.assertIn("mSaving && Settings::gui().mControllerMenus", self.patch)
        self.assertIn("setKeyFocusWidget(mOkButton)", self.patch)
        self.assertIn("phase=dialog_ready saving=", self.patch)

    def test_ps3_traces_are_scoped(self):
        self.assertGreaterEqual(self.patch.count("#ifdef __PSL1GHT__"), 2)

    def test_applier_is_idempotent(self):
        self.assertIn("apply --reverse --check", self.applier)
        self.assertIn("apply --check", self.applier)

    def test_packager_pins_save_ready_image(self):
        self.assertIn("92a59784e6a384f2", self.packager)
        self.assertIn("phase=focus_reset name=return", self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)

    def test_stager_forbids_automatic_osk_and_hardware_claim(self):
        self.assertIn("d506ca7af1f1fd00", self.stager)
        self.assertIn("automatic_save_osk_allowed = $false", self.stager)
        self.assertIn("physical_ps3_evidence = $false", self.stager)


if __name__ == "__main__":
    unittest.main()
