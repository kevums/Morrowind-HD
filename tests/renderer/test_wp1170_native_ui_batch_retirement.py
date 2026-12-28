import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1170-ps3-native-ui-batch-retirement.patch"
APPLIER = ROOT / "scripts/apply-openmw-native-ui-batch-retirement-wp1170.sh"
PACKAGER = ROOT / "scripts/package-openmw-nativepack-wp1170.sh"
STAGER = ROOT / "scripts/stage-native-menu-save-reload-rpcs3-wp1170.ps1"


class NativeUiBatchRetirementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_ps3_draw_consumes_each_collected_batch_once(self) -> None:
        draw_gate = self.overlay.index("if (!mNativeBatchPending)")
        consume = self.overlay.index("mNativeBatchPending = false;", draw_gate)
        batch_read = self.overlay.index("const std::vector<Batch>& vec", consume)
        self.assertLess(draw_gate, consume)
        self.assertLess(consume, batch_read)

    def test_collect_rearms_after_clearing_the_single_buffer(self) -> None:
        clear = self.overlay.index("mBatchVector[mWriteTo].clear();")
        rearm = self.overlay.index("mNativeBatchPending = true;", clear)
        self.assertLess(clear, rearm)
        self.assertIn("static const int sNumBuffers = 1;", self.applier)

    def test_change_is_ps3_scoped_and_requires_cumulative_ui_fixes(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("WP1168 native UI rejection detail", self.applier)
        self.assertIn("backend reason", self.applier)

    def test_applier_is_idempotent(self) -> None:
        self.assertIn("mNativeBatchPending", self.applier)
        self.assertIn("ALREADY_APPLIED", self.applier)
        self.assertIn("git -C \"${source_root}\" apply --check", self.applier)

    def test_packager_pins_the_exact_single_player_cell_image(self) -> None:
        self.assertIn(
            "496df45fbd1df6af4e74370057cae6ad3cd57c4a95d0a421131c0a2a4ba4a8e3",
            self.packager,
        )
        self.assertIn("MyGUIPlatform::Drawable::drawImplementation", self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("make_self_npdrm", self.packager)

    def test_menu_gate_stages_the_retired_ui_image(self) -> None:
        self.assertIn(
            "c6ad09f4b114ed0003e782d968d33f110a7873ca8aab367066b1b0f21a46cc5d",
            self.stager,
        )
        self.assertIn("native_ui_batch_retirement", self.stager)
        self.assertIn("native_ui_stale_replay_allowed = $false", self.stager)
        self.assertIn("./USRDIR/EBOOT.BIN", self.stager)
        self.assertIn("controller menus = true", self.stager)
        self.assertIn("controller_generated_save_name_required", self.stager)
        self.assertIn("./USRDIR/config/openmw/settings.cfg", self.stager)


if __name__ == "__main__":
    unittest.main()
