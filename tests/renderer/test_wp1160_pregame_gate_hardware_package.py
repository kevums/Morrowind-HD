from pathlib import Path
import json
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1160PreGameGateHardwarePackageTest(unittest.TestCase):
    def test_stage_and_package_pin_the_snapshot_image(self) -> None:
        stage = (
            ROOT / "tools/stage_pregame_gate_hardware_wp1160.py"
        ).read_text(encoding="utf-8")
        package = (
            ROOT / "scripts/package-pregame-gate-hardware-wp1160.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("WP-1160-HARDWARE", stage)
        self.assertIn('"pregame_gate_snapshot": True', stage)
        self.assertIn(
            '"optional_performance_and_marker_nonfatal": True', stage
        )
        self.assertIn('"tes3mp_session_layer_compiled": False', stage)
        self.assertIn(
            "75dfaf9b370a1dbba4b6635bb84c0f4dd4816125c4ae57a40a061ee6988f0e30",
            stage,
        )
        self.assertIn("OPENMW_PS3_PHYSICAL_EXPECTED_FILES=\"385\"", package)
        self.assertIn("OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE=\"1\"", package)

    def test_hardware_report_preserves_the_evidence_boundary(self) -> None:
        report = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1160-pregame-gate-hardware-package.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(report["physical_hardware_result"], "pending")
        self.assertFalse(report["bethesda_game_data_included"])
        self.assertTrue(report["single_player_first"])
        self.assertFalse(report["tes3mp_session_layer_compiled"])
        self.assertEqual(len(report["owner_provided_branding_assets_included"]), 4)


if __name__ == "__main__":
    unittest.main()
