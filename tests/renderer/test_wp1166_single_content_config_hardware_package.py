from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1166SingleContentConfigHardwarePackageTest(unittest.TestCase):
    def test_stage_pins_the_rpc3_proven_config_repair(self) -> None:
        source = (
            ROOT / "tools/stage_single_content_config_hardware_wp1166.py"
        ).read_text(encoding="utf-8")
        self.assertIn("WP-1166-HARDWARE", source)
        self.assertIn("WP-1165-SINGLE-CONTENT-CONFIG", source)
        self.assertIn("wp1165-single-content-config-rpcs3-0002", source)
        self.assertIn('"installation_content_declarations": 1', source)
        self.assertIn('"user_content_declarations": 0', source)
        self.assertIn('"tes3mp_session_layer_compiled": False', source)

    def test_package_contract_includes_managed_config_and_icons(self) -> None:
        script = (
            ROOT / "scripts/package-single-content-config-hardware-wp1166.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("wp1166-v1.97-single-content-config-hardware", script)
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_FILES="386"', script)
        self.assertIn("USRDIR/config/openmw/openmw.cfg", script)
        self.assertIn("OPENMW_PS3_PHYSICAL_MANAGED_CONFIG_SHA256", script)
        self.assertIn(
            "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b",
            script,
        )
        stage = (
            ROOT / "tools/stage_single_content_config_hardware_wp1166.py"
        ).read_text(encoding="utf-8")
        self.assertIn("owner-safe", stage)
        self.assertIn("bethesda_game_data_included", (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8"))

        generic = (
            ROOT / "scripts/package-physical-video-handoff-wp939.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("expected_managed_config_sha256", generic)
        self.assertIn(
            "/USRDIR/config/openmw/openmw.cfg=1:", generic
        )


if __name__ == "__main__":
    unittest.main()
