import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SHA256 = "950c307e4aadcbb65ed42018d43dc2a2f6b8bc8018c03b53b6562ba1bc86b55b"
EBOOT_SHA256 = "ab9c18435a0c6888831a422c94a852d2fd26999c82486602df7780d4a89363d0"
LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Ps3DisplaySettingsUiContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1209-ps3-display-settings-ui.patch"
        ).read_text(encoding="utf-8")
        cls.runtime_cpp = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.runtime_hpp = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.hpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1209-ps3-display-settings-ui.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1209-ps3-display-settings-ui-rpcs3-0002/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1209-ps3-display-settings-ui-hardware-save-safe"
        )

    def test_authoritative_options_ui_exposes_every_display_profile(self) -> None:
        self.assertIn('name="Ps3DisplayTab"', self.patch)
        self.assertIn('value=" PS3 DISPLAY "', self.patch)
        for label in (
            "720p / 60 (2D)",
            "1080p / 30 (2D)",
            "720p / 30 Frame Packed 3D",
            "720p / 30 Frame Sequential 3D",
            "1080p / 30 Side-by-Side 3D",
        ):
            self.assertIn(label, self.patch)
        self.assertIn('name="Ps3StereoDepth"', self.patch)
        self.assertIn('<Property key="Range" value="21"/>', self.patch)

    def test_ui_saves_existing_record_and_requires_restart(self) -> None:
        for token in (
            "nativeDisplaySettings()",
            "saveNativeDisplaySettings(",
            "mPs3DisplaySettingsDirty",
            "Could not save PS3 display settings. Press OK to retry.",
            "Restart OpenMW to apply the new display mode.",
        ):
            self.assertIn(token, self.patch + self.runtime_hpp)
        self.assertIn(
            "updated = sNativeBootSelection", self.runtime_cpp
        )
        self.assertIn(
            "savedata.save(Input::encodePreGameSelection(updated))",
            self.runtime_cpp,
        )
        self.assertIn("restart_required=1", self.runtime_cpp)

    def test_saved_choice_precedes_legacy_package_sentinels(self) -> None:
        self.assertIn(
            "if (framePackedRequested && !result.loadedValidRecord)",
            self.runtime_cpp,
        )
        self.assertIn(
            "if (sideBySide1080pRequested() && !result.loadedValidRecord)",
            self.runtime_cpp,
        )
        self.assertIn("initializeNativeBootProfile()", self.runtime_cpp)
        self.assertNotIn("runNativePreGame();", self.runtime_cpp)

    def test_rpcs3_saved_handoff_stereo_and_inherited_renderer_pass(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["ps3_display_settings_gate_passed"])
        self.assertTrue(
            self.runtime["ps3_display_settings_layout_contract_passed"]
        )
        self.assertEqual(self.runtime["ps3_display_profile_choices"], 5)
        self.assertEqual(self.runtime["ps3_stereo_depth_steps"], 21)
        self.assertEqual(self.runtime["diagnostic_saved_display_profile"], 4)
        self.assertEqual(self.runtime["diagnostic_saved_stereo_depth_step"], 10)
        self.assertTrue(self.runtime["ps3_display_boot_profile_observed"])
        self.assertTrue(self.runtime["pregame_record_restored"])
        self.assertEqual(self.runtime["side_by_side_1080p_left_world_draws"], 6)
        self.assertEqual(self.runtime["side_by_side_1080p_right_world_draws"], 6)
        self.assertEqual(self.runtime["total_object_instances_accepted"], 108)
        self.assertEqual(self.runtime["resolved_model_cache_total_hits"], 185)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_verified_package_contains_ui_but_no_save_or_game_data(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, 26509760)
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.22")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        stage = self.stage_root / "stage"
        self.assertEqual(sha256_file(stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256)
        layout = (
            stage
            / "USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout"
        )
        self.assertEqual(sha256_file(layout), LAYOUT_SHA256)
        self.assertTrue(
            (stage / "USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
            .is_file()
        )
        self.assertFalse(
            (stage / "USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
            .exists()
        )
        self.assertEqual(list(stage.rglob("*.omwsave")), [])
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in stage.rglob("*")
                if path.is_file()
            )
        )

    def test_wp1209_does_not_claim_to_fix_performance(self) -> None:
        scope = self.report["performance_scope"]
        self.assertFalse(scope["new_performance_optimization_in_wp1209"])
        self.assertFalse(scope["physical_performance_improvement_claimed"])
        self.assertIn("pending", scope["loading_and_frame_rate_issue_status"])


if __name__ == "__main__":
    unittest.main()
