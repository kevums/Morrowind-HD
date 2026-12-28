from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1173-controller-menu-focus-and-dialog-cursor.patch"
APPLIER = ROOT / "scripts/apply-openmw-controller-menu-focus-wp1173.sh"
PACKAGER = ROOT / "scripts/package-openmw-nativepack-wp1173.sh"
STAGER = ROOT / "scripts/stage-controller-menu-focus-rpcs3-wp1173.ps1"


class ControllerMenuFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_menu_becomes_visible_before_focus_assignment(self):
        added_visibility = cls_line = "+        Layout::setVisible(visible);"
        self.assertIn(added_visibility, self.patch)
        self.assertLess(self.patch.index(cls_line), self.patch.index('mButtons["return"]'))

    def test_controller_dialog_disables_mouse_cursor_interception(self):
        self.assertIn("mDisableGamepadCursor = Settings::gui().mControllerMenus", self.patch)
        self.assertIn("phase=save_controller button=", self.patch)

    def test_dialog_trace_is_ps3_only(self):
        self.assertIn("#ifdef __PSL1GHT__", self.patch)

    def test_applier_is_idempotent(self):
        self.assertIn("apply --reverse --check", self.applier)
        self.assertIn("apply --check", self.applier)

    def test_packager_pins_controller_focus_image(self):
        self.assertIn("1259c5bccf4ea77b", self.packager)
        self.assertIn("phase=save_controller button=", self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)

    def test_stager_preserves_physical_evidence_boundary(self):
        self.assertIn("63b9e28375ba31c0", self.stager)
        self.assertIn("physical_ps3_evidence = $false", self.stager)
        self.assertIn("hardware_test_requested = $false", self.stager)


if __name__ == "__main__":
    unittest.main()
