from pathlib import Path
import json
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1158FcloseOnlyHardwarePackageTest(unittest.TestCase):
    def test_stage_and_package_pin_the_close_only_image(self) -> None:
        stage = (
            ROOT / "tools/stage_fclose_only_hardware_wp1158.py"
        ).read_text(encoding="utf-8")
        package = (
            ROOT / "scripts/package-fclose-only-hardware-wp1158.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("WP-1158-HARDWARE", stage)
        self.assertIn('"explicit_file_flush": False', stage)
        self.assertIn('"fclose_flush": True', stage)
        self.assertIn('"tes3mp_session_layer_compiled": False', stage)
        self.assertIn("7affd8ac61edd631a9685867459ca54e0758950adb74401ab300b2f0c4b5d641", stage)
        self.assertIn("OPENMW_PS3_PHYSICAL_EXPECTED_FILES=\"385\"", package)
        self.assertIn("OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE=\"1\"", package)

    def test_hardware_report_has_no_success_claim(self) -> None:
        report = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1158-fclose-only-hardware-package.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(report["physical_hardware_result"], "pending")
        self.assertFalse(report["bethesda_game_data_included"])
        self.assertTrue(report["single_player_first"])
        self.assertFalse(report["tes3mp_session_layer_compiled"])
        self.assertEqual(len(report["owner_provided_branding_assets_included"]), 4)


if __name__ == "__main__":
    unittest.main()
