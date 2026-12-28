from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
AUTOMATION = ROOT / "platform" / "ps3" / "frontend" / "Ps3PreGameRuntime.cpp"
STAGE_TOOL = ROOT / "tools" / "stage_auto_filter_off_world_wp891.py"
PACKAGER = ROOT / "scripts" / "package-auto-filter-off-world-wp891.sh"
INSTRUCTIONS = ROOT / "docs" / "wp891-hardware-auto-visible-world-check.md"
RETIRED = ROOT / "docs" / "wp890-hardware-visible-world-check.md"
REPORT = ROOT / "reports" / "dependencies" / "wp891-auto-filter-off-world-handoff.json"


class AutoFilterOffWorldEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.automation = AUTOMATION.read_text(encoding="utf-8")
        cls.stage_tool = STAGE_TOOL.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.instructions = INSTRUCTIONS.read_text(encoding="utf-8")
        cls.retired = RETIRED.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_automation_changes_only_tes3mp_and_retains_filter_off(self) -> None:
        self.assertIn("AutomationSelectTes3mpFrame", self.automation)
        self.assertNotIn("AutomationSelectScanlinesFrame", self.automation)
        self.assertNotIn("AutomationSelectCrtFrame", self.automation)
        self.assertIn("retain OFF", self.automation)
        self.assertEqual(self.report["implementation"]["automatic_presentation_filter"], "OFF")

    def test_package_identity_and_raw_inventory_are_pinned(self) -> None:
        package = self.report["package"]
        self.assertEqual(package["title"], "OpenMW PS3 WP891 WORLD AUTO")
        self.assertEqual(package["version"], "01.71")
        self.assertEqual(package["bytes"], 21016624)
        self.assertEqual(
            package["sha256"],
            "8f98a0402576ee7ea73ba93d25340f188679133923fdfc70d6b1970eb453a600",
        )
        self.assertEqual(package["files"], 361)
        self.assertEqual(package["directories"], 64)
        self.assertTrue(package["raw_inventory_verified"])

    def test_generated_payload_has_no_bethesda_content(self) -> None:
        self.assertFalse(self.report["package"]["bethesda_or_third_party_content"])
        self.assertIn("--forbid-path /USRDIR/openmw/Morrowind.esm", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Tribunal.esm", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Bloodmoon.esm", self.packager)
        self.assertIn('"base_package_required_first": False', self.stage_tool)

    def test_exact_final_stage_passed_with_filter_off(self) -> None:
        final_run = self.report["passing_runs"][1]
        self.assertEqual(final_run["input"], "exact final package stage")
        self.assertTrue(final_run["passed"])
        self.assertEqual(final_run["presentation_filter"], 0)
        self.assertEqual(final_run["nonzero_filter_lines"], 0)
        self.assertTrue(final_run["cell_activation_observed"])
        self.assertTrue(final_run["process_alive_after_grace"])
        self.assertGreater(final_run["world_draws"], 0)
        self.assertGreater(final_run["geometry_uploads"], 0)
        self.assertEqual(final_run["fatal_lines"], 0)

    def test_hardware_instructions_are_automatic_not_manual(self) -> None:
        self.assertIn("do not navigate", self.instructions)
        self.assertIn("Do not press buttons", self.instructions)
        self.assertIn("presentation-filter OFF", self.instructions)
        self.assertIn("Do not use WP-890", self.retired)
        self.assertIn("superseded by WP-891", self.retired)

    def test_physical_geometry_remains_pending(self) -> None:
        physical = self.report["physical_observation"]
        self.assertFalse(physical["in_game_geometry_seen_before_wp891"])
        self.assertFalse(physical["automated_draw_markers_count_as_visible_geometry"])
        self.assertTrue(physical["hardware_test_needed"])
        self.assertFalse(physical["hardware_test_completed"])


if __name__ == "__main__":
    unittest.main()
