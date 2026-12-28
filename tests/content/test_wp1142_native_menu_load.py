from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stage_owned_base_morrowind_native_menu_load_wp1142 as stage_wp1142


class Wp1142NativeMenuLoadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixture_runner = (
            ROOT
            / "scripts/run-owned-base-morrowind-save-fixture-rpcs3-wp1142.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.load_runner = (
            ROOT
            / "scripts/run-owned-base-morrowind-native-menu-load-rpcs3-wp1142.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.base_runner = (
            ROOT / "scripts/run-game-shell-rpcs3-wp705.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.report = json.loads(
            (
                ROOT / "reports/content/wp1142-native-menu-load-current-renderer.json"
            ).read_text(encoding="utf-8")
        )

    def test_fixture_is_explicitly_post_chargen_and_diagnostic_only(self) -> None:
        config = stage_wp1142.fixture_config(
            "start=old\nskip-menu=false\nnew-game=true\ncontent=Morrowind.esm\n"
        )
        self.assertIn("start=Unknown Shipwreck, Cabin", config)
        self.assertIn("skip-menu=true", config)
        self.assertIn("new-game=false", config)
        self.assertNotIn("start=old", config)
        for token in (
            "fixture_bypasses_character_creation",
            "wp1142_fixture_physical_ps3_claimed = $false",
            "physical_ps3_evidence = $false",
        ):
            self.assertIn(token, self.fixture_runner)

    def test_load_returns_control_to_authentic_title_menu(self) -> None:
        config = stage_wp1142.native_menu_config(
            "start=old\nskip-menu=true\nnew-game=true\ncontent=Morrowind.esm\n"
        )
        self.assertNotIn("start=", config)
        self.assertIn("skip-menu=false", config)
        self.assertIn("new-game=false", config)
        for token in (
            "'-ShowWindow'",
            "Reading save file Autosave\\.omwsave",
            "Loading saved game 'Autosave' for character 'player'",
            "Unknown Shipwreck, Cabin",
            "$legacySelectorCount -eq 0",
            "$newGameCount -eq 0",
            "wp1142_load_readback_world_geometry_claimed = $false",
            "physical_ps3_evidence = $false",
        ):
            self.assertIn(token, self.load_runner)

    def test_visible_window_is_opt_in_only(self) -> None:
        self.assertIn("[switch] $ShowWindow", self.base_runner)
        self.assertIn("if (-not $ShowWindow)", self.base_runner)
        self.assertIn("$startParameters.WindowStyle = 'Hidden'", self.base_runner)

    def test_report_pins_current_image_and_preserves_claim_boundary(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], self.report["checks_total"])
        self.assertEqual(self.report["eboot_sha256"], stage_wp1142.EBOOT_SHA256)
        self.assertEqual(self.report["load"]["read_save_count"], 1)
        self.assertEqual(self.report["load"]["loaded_save_count"], 1)
        self.assertEqual(self.report["load"]["native_world_draws"], 15)
        self.assertEqual(self.report["load"]["geometry_uploads"], 15)
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["completion_claimed"])


if __name__ == "__main__":
    unittest.main()
