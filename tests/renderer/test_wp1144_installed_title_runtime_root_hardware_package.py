from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = ROOT / (
    "artifacts/updates/wp1144-v1.86-installed-title-runtime-root-hardware"
)
PACKAGE = PACKAGE_ROOT / (
    "openmw-ps3-wp1144-v1.86-installed-title-runtime-root-hardware-"
    "update.gnpdrm.pkg"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Wp1144InstalledTitleRuntimeRootHardwarePackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage_script = (
            ROOT / "tools/stage_installed_title_runtime_root_hardware_wp1144.py"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-installed-title-runtime-root-hardware-wp1144.sh"
        ).read_text(encoding="utf-8")
        cls.base_packager = (
            ROOT / "scripts/package-physical-video-handoff-wp939.sh"
        ).read_text(encoding="utf-8")
        cls.instructions = (
            ROOT / "docs/wp1144-hardware-installed-title-runtime-root-check.md"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/dependencies/"
                "wp1144-installed-title-runtime-root-hardware-package.json"
            ).read_text(encoding="utf-8")
        )
        cls.raw_verification = json.loads(
            (PACKAGE_ROOT / "PACKAGE-WP1144-VERIFICATION.json").read_text(
                encoding="utf-8"
            )
        )

    def test_stage_and_package_pin_installed_root_image(self) -> None:
        for token in (
            "2cb4e60+wp1143",
            "e4b86d41cd977a3f7ca76d1527b2abb50c724b1bca864d98ed68fd83bcec55e0",
            "3a3011edc461d25c19d3834f9287bfa38f9603eb373c24412f586cd293d3f6a3",
            "/dev_hdd0/game/OMWP00010/USRDIR",
            "expected_session_selector=None",
            '"physical_hardware_result": "pending"',
        ):
            self.assertIn(token, self.stage_script + self.packager)
        self.assertIn("OPENMW_PS3_PHYSICAL_RUNTIME_ROOT", self.base_packager)

    def test_stage_config_has_no_development_root(self) -> None:
        config = (
            PACKAGE_ROOT / "stage/USRDIR/openmw/openmw.cfg"
        ).read_text(encoding="utf-8")
        self.assertNotIn("/app_home", config)
        self.assertIn(
            'data="/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/'
            'owned-goty-v1/content"',
            config,
        )
        self.assertIn("skip-menu=false", config)

    def test_raw_package_pins_fixture_and_excludes_game_data(self) -> None:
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
        self.assertEqual(PACKAGE.stat().st_size, 26476256)
        self.assertEqual(
            sha256_file(PACKAGE),
            "2fcd64e7dac0a13f16afa76dd936f8c0bb369e245f39bf1bf1238f59af0ac62c",
        )
        self.assertIn(PACKAGE.name, self.instructions)
        self.assertIn(
            "2fcd64e7dac0a13f16afa76dd936f8c0bb369e245f39bf1bf1238f59af0ac62c",
            self.instructions,
        )

    def test_claims_remain_single_player_and_physical_pending(self) -> None:
        package = self.report["package"]
        boundary = self.report["hardware_boundary"]
        self.assertTrue(package["all_four_iteration_icons_included"])
        self.assertFalse(package["bethesda_game_data_included"])
        self.assertFalse(package["tes3mp_session_layer_compiled"])
        self.assertEqual(
            boundary["single_player_physical_load_to_cabin"],
            "pending_wp1144_v1_86",
        )
        self.assertFalse(boundary["single_player_broad_world_complete"])
        self.assertEqual(
            boundary["tes3mp_physical_start_to_visible_world"],
            "open_not_tested_and_parked",
        )


if __name__ == "__main__":
    unittest.main()
