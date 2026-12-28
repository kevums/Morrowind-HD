from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1164NonfatalVideoConfirmationHardwarePackageTest(unittest.TestCase):
    def test_stage_pins_the_accepted_single_player_image(self) -> None:
        source = (
            ROOT
            / "tools/stage_nonfatal_video_confirmation_hardware_wp1164.py"
        ).read_text(encoding="utf-8")
        self.assertIn("WP-1164-HARDWARE", source)
        self.assertIn(
            "WP-1163-NONFATAL-PREGAME-VIDEO-CONFIRMATION", source
        )
        self.assertIn(
            "5e82d8941c736bce880f9a4ac3f7b60e3298c74550278449371a99913146ab28",
            source,
        )
        self.assertIn('"video_confirmation_advisory": True', source)
        self.assertIn('"tes3mp_session_layer_compiled": False', source)

    def test_package_contract_includes_all_iteration_media(self) -> None:
        script = (
            ROOT
            / "scripts/package-nonfatal-video-confirmation-hardware-wp1164.sh"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "wp1164-v1.96-nonfatal-video-confirmation-hardware", script
        )
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_FILES="385"', script)
        report = (
            ROOT
            / "reports/dependencies/"
            "wp1164-nonfatal-video-confirmation-hardware-package.json"
        ).read_text(encoding="utf-8")
        for name in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(name, report)
        self.assertIn('"bethesda_game_data_included": false', report)
        self.assertIn('"tes3mp_session_layer_compiled": false', report)


if __name__ == "__main__":
    unittest.main()
