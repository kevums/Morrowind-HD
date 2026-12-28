import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stage_owned_goty_native_menu_boot_wp1065 as stage_wp1065


class NativeMenuStageContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = (
            ROOT / "scripts/run-owned-goty-native-menu-boot-rpcs3-wp1065.ps1"
        ).read_text(encoding="utf-8")

    def test_stock_menu_replaces_every_diagnostic_start_directive(self):
        source = "\n".join(
            (
                "encoding=win1252",
                "start=Unknown Shipwreck, Cabin",
                "skip-menu=true",
                "new-game=true",
                "data=/app_home/openmw/data",
            )
        )
        configured = stage_wp1065.native_menu_config(source)
        self.assertIn("encoding=win1252\n", configured)
        self.assertIn("data=/app_home/openmw/data\n", configured)
        self.assertIn("skip-menu=false\n", configured)
        self.assertIn("new-game=false\n", configured)
        self.assertNotIn("start=", configured)
        self.assertNotIn("skip-menu=true", configured)
        self.assertNotIn("new-game=true", configured)

    def test_route_automation_and_blue_selector_sentinels_are_removed(self):
        removed = {
            path.as_posix() for path in stage_wp1065.REMOVED_DIAGNOSTIC_PATHS
        }
        self.assertEqual(len(removed), 10)
        for required in (
            "USRDIR/openmw/session-mode.txt",
            "USRDIR/openmw/wp1053-osk-container-reservation.enabled",
            "USRDIR/openmw/wp1061-canonical-class-choice.enabled",
            "USRDIR/openmw/wp894-single-player.enabled",
        ):
            self.assertIn(required, removed)

    def test_saved_presentation_and_graphics_sentinels_remain_available(self):
        removed = {
            path.as_posix() for path in stage_wp1065.REMOVED_DIAGNOSTIC_PATHS
        }
        self.assertNotIn("USRDIR/openmw/wp954-direct-defaults.enabled", removed)
        self.assertNotIn("USRDIR/openmw/wp957-graphics-quality.enabled", removed)

    def test_single_player_link_does_not_require_a_tes3mp_skip_record(self):
        self.assertIn("$singlePlayerBaseMarkerMismatch", self.runner)
        passed = self.runner[
            self.runner.index("$passed = $stageMatched") :
            self.runner.index("$result.work_package")
        ]
        self.assertIn("$headlessGate", passed)
        self.assertIn("$engineMenuBoundaryGate", passed)
        self.assertNotIn("$baseExitCode -eq 0", passed)


if __name__ == "__main__":
    unittest.main()
