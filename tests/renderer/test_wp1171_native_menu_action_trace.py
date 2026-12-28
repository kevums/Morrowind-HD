from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1171-ps3-native-menu-action-trace.patch"
APPLIER = ROOT / "scripts/apply-openmw-native-menu-action-trace-wp1171.sh"
PACKAGER = ROOT / "scripts/package-openmw-nativepack-wp1171.sh"
STAGER = ROOT / "scripts/stage-native-menu-action-trace-rpcs3-wp1171.ps1"
RUNNER = ROOT / "scripts/run-pregame-gate-rpcs3-wp1159.ps1"
TRACE_RUNNER = ROOT / "scripts/run-native-menu-action-trace-rpcs3-wp1171.ps1"


class NativeMenuActionTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.trace_runner = TRACE_RUNNER.read_text(encoding="utf-8")

    def test_trace_covers_action_menu_and_dialog_boundaries(self):
        for phase in (
            "phase=execute",
            "phase=toggle",
            "phase=controller",
            "phase=click",
            "phase=layout",
            "phase=dialog_mode",
            "phase=dialog_open",
            "phase=dialog_ok",
            "phase=dialog_accept",
            "phase=save_dispatch",
        ):
            self.assertIn(phase, self.patch)

    def test_trace_is_ps3_only(self):
        self.assertGreaterEqual(self.patch.count("#ifdef __PSL1GHT__"), 10)

    def test_applier_is_idempotent(self):
        self.assertIn("apply --reverse --check", self.applier)
        self.assertIn("apply --check", self.applier)

    def test_packager_pins_trace_image_and_excludes_tes3mp(self):
        self.assertIn("c0f6523d2173894b", self.packager)
        self.assertIn('"280680"', self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("phase=save_dispatch", self.packager)

    def test_stager_preserves_authentic_menu_route(self):
        self.assertIn("stage-native-menu-save-reload-rpcs3-wp1170.ps1", self.stager)
        self.assertIn("aba133330484e433", self.stager)
        self.assertIn("hardware_test_requested = $false", self.stager)
        self.assertIn("physical_ps3_evidence = $false", self.stager)

    def test_runner_retires_native_world_markers(self):
        for name in (
            "openmw_ps3_wp790_native_world_active.txt",
            "openmw_ps3_wp795_native_world_present_trace.txt",
            "openmw_ps3_wp800_native_world_draw.txt",
            "openmw_ps3_wp800_native_world_frame.ppm",
            "openmw_ps3_wp800_native_world_readback.txt",
        ):
            self.assertIn(name, self.runner)

    def test_trace_runner_owns_title_junction_and_analyzes_tty(self):
        self.assertIn("ItemType Junction", self.trace_runner)
        self.assertIn("Refusing to remove an unexpected RPCS3 title path", self.trace_runner)
        self.assertIn("phase=save_dispatch", self.trace_runner)
        self.assertIn("physical_ps3_evidence", self.trace_runner)


if __name__ == "__main__":
    unittest.main()
