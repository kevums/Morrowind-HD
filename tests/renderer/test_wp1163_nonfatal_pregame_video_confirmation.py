from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1163NonfatalPreGameVideoConfirmationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.display = (
            ROOT / "platform/ps3/frontend/Ps3CpuDisplay.cpp"
        ).read_text(encoding="utf-8")
        cls.runtime = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.shell = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")

    def test_successful_configure_makes_confirmation_advisory(self) -> None:
        configure = self.display.index("videoConfigure(")
        confirm = self.display.index("videoGetState(", configure)
        buffers = self.display.index("gcmSetDisplayBuffer(", confirm)
        advisory = self.display[confirm:buffers]
        self.assertNotIn('fail("video_confirm"', advisory)
        self.assertIn("mVideoConfirmationResult = result", advisory)
        self.assertIn("mVideoConfirmationAccepted = true", advisory)

    def test_confirmation_diagnostics_cross_the_runtime_boundary(self) -> None:
        for field in (
            "videoConfirmationResult",
            "videoConfirmationObservedState",
            "videoConfirmationObservedResolution",
            "videoConfirmationStateAccepted",
            "videoConfirmationResolutionMatched",
            "videoConfirmationAccepted",
        ):
            self.assertIn(field, self.runtime)

    def test_root_snapshot_identifies_the_next_physical_boundary(self) -> None:
        self.assertIn(
            "OPENMW_PS3_PREGAME_GATE schema=3 build=1163", self.shell
        )
        self.assertIn("return 1163;", self.shell)
        for field in (
            "confirm_result=%d",
            "confirm_state=%u",
            "confirm_resolution=0x%02x",
            "confirm_state_ok=%u",
            "confirm_resolution_match=%u",
            "confirm_accepted=%u",
        ):
            self.assertIn(field, self.shell)

    def test_wp1162_hardware_mismatch_is_archived_exactly(self) -> None:
        evidence = (
            ROOT
            / "reports/runtime/wp1162-v1.95-hardware-xmb-0001"
            / "openmw_ps3_wp1143_installed_runtime_root.txt"
        ).read_text(encoding="utf-8")
        self.assertIn("schema=2 build=1161 phase=4 status=2", evidence)
        self.assertIn("display_stage=video_confirm native_result=-1", evidence)
        self.assertIn("command_bytes=1048576 host_bytes=2097152", evidence)


if __name__ == "__main__":
    unittest.main()
