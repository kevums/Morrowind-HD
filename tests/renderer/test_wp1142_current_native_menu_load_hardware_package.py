from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / (
    "artifacts/updates/wp1142-v1.85-current-native-menu-load-hardware/"
    "openmw-ps3-wp1142-v1.85-current-native-menu-load-hardware-update.gnpdrm.pkg"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Wp1142CurrentNativeMenuLoadHardwarePackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (
            ROOT / "tools/stage_current_native_menu_load_hardware_wp1142.py"
        ).read_text(encoding="utf-8")
        cls.base_stage = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-current-native-menu-load-hardware-wp1142.sh"
        ).read_text(encoding="utf-8")
        cls.base_packager = (
            ROOT / "scripts/package-physical-video-handoff-wp939.sh"
        ).read_text(encoding="utf-8")
        cls.instructions = (
            ROOT / "docs/wp1142-hardware-current-native-menu-load-check.md"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/dependencies/"
                "wp1142-current-native-menu-load-hardware-package.json"
            ).read_text(encoding="utf-8")
        )
        cls.raw_verification = json.loads(
            (
                PACKAGE.parent / "PACKAGE-WP1142-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_pins_current_menu_load_payload_and_owner_boundary(self) -> None:
        for token in (
            "2864106",
            "e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709",
            "2115d2ee69de7d3bfecda4c454661937ad9a962f44db862fae322dbe1ef383b1",
            "07c8dd42e2d728a291f64bb39e1dcbd0e08f607b64c4056d86c68d6236f00974",
            "expected_session_selector=None",
            '"bethesda_game_data_included": False',
            '"physical_hardware_result": "pending"',
        ):
            self.assertIn(token, self.stage + self.base_stage)

    def test_native_menu_package_mode_is_narrow_and_default_is_preserved(self) -> None:
        self.assertIn('OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"', self.packager)
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE="skip-menu=false"', self.packager)
        self.assertIn("OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE:-0", self.base_packager)
        self.assertIn("--forbid-path /USRDIR/openmw/session-mode.txt", self.base_packager)
        self.assertIn("--expected-path /USRDIR/openmw/session-mode.txt", self.base_packager)

    def test_package_contains_exact_fixture_and_no_game_data(self) -> None:
        self.assertTrue(self.raw_verification["verified"])
        self.assertEqual(self.raw_verification["files"], 385)
        fixture = self.raw_verification["expected_file_prefixes"][
            "/USRDIR/userdata/openmw/saves/player/Autosave.omwsave"
        ]
        self.assertEqual(fixture["bytes"], 16347)
        self.assertEqual(
            fixture["sha256"],
            "07c8dd42e2d728a291f64bb39e1dcbd0e08f607b64c4056d86c68d6236f00974",
        )
        for path in (
            "/USRDIR/openmw/Morrowind.esm",
            "/USRDIR/openmw/Tribunal.esm",
            "/USRDIR/openmw/Bloodmoon.esm",
            "/USRDIR/openmw/session-mode.txt",
        ):
            self.assertIn(path, self.raw_verification["forbidden_paths_absent"])

    def test_final_package_and_handoff_hash_match(self) -> None:
        self.assertEqual(PACKAGE.stat().st_size, 26475904)
        self.assertEqual(
            sha256_file(PACKAGE),
            "ceb759419d36dac26c6bfd12c3ebb743f5ac0970b2c80487455f25a0031c2af5",
        )
        self.assertIn(PACKAGE.name, self.instructions)
        self.assertIn(
            "ceb759419d36dac26c6bfd12c3ebb743f5ac0970b2c80487455f25a0031c2af5",
            self.instructions,
        )

    def test_sdoj_is_already_incorporated_and_claims_remain_bounded(self) -> None:
        audit = self.report["sdoj_video_audit"]
        boundary = self.report["hardware_boundary"]
        owner_data = self.report["owner_data_install"]
        self.assertFalse(audit["new_display_change_required"])
        self.assertEqual(audit["already_incorporated_by"], "WP1065")
        self.assertEqual(owner_data["title_id"], "OMWP00010")
        self.assertEqual(
            owner_data["sha256"],
            "e5decc9f88669dd62065d1a314908fa7adc7c0b8f5090490728b5f6a70a719d0",
        )
        self.assertEqual(owner_data["current_v1_85_registered_content"], ["Morrowind.esm"])
        self.assertIn(owner_data["package_path"], self.instructions)
        self.assertIn(owner_data["sha256"], self.instructions)
        self.assertEqual(
            boundary["single_player_physical_load_to_cabin"],
            "pending_wp1142_v1_85",
        )
        self.assertFalse(boundary["single_player_broad_world_complete"])
        self.assertEqual(
            boundary["tes3mp_physical_start_to_visible_world"],
            "open_not_tested_and_parked",
        )


if __name__ == "__main__":
    unittest.main()
