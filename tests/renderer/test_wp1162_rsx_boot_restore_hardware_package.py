from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1162RsxBootRestoreHardwarePackageTest(unittest.TestCase):
    def test_stage_pins_the_accepted_single_player_image(self) -> None:
        source = (
            ROOT / "tools/stage_rsx_boot_restore_hardware_wp1162.py"
        ).read_text(encoding="utf-8")
        self.assertIn("WP-1162-HARDWARE", source)
        self.assertIn("WP-1161-PHYSICAL-RSX-BOOT", source)
        self.assertIn(
            "5221b965c2f2c098fc94a9bc53c742ae98ceb78fb5dadebd639d11d170da2144",
            source,
        )
        self.assertIn("tes3mp_session_layer_compiled\": False", source)
        self.assertIn("rsx_host_memory_bytes\": 2097152", source)

    def test_package_contract_includes_all_iteration_media(self) -> None:
        script = (
            ROOT / "scripts/package-rsx-boot-restore-hardware-wp1162.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("wp1162-v1.95-rsx-boot-restore-hardware", script)
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_FILES="385"', script)
        report = (
            ROOT
            / "reports/dependencies/wp1162-rsx-boot-restore-hardware-package.json"
        ).read_text(encoding="utf-8")
        for name in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(name, report)
        self.assertIn('"bethesda_game_data_included": false', report)
        self.assertIn('"tes3mp_session_layer_compiled": false', report)


if __name__ == "__main__":
    unittest.main()
