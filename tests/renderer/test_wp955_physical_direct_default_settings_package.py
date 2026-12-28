from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / (
    "artifacts/updates/wp955-v1.84-single-player-direct-default-settings/"
    "openmw-ps3-wp955-v1.84-single-player-direct-default-settings-update.gnpdrm.pkg"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Wp955PhysicalDirectDefaultSettingsPackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (
            ROOT / "tools/stage_physical_direct_default_settings_wp955.py"
        ).read_text(encoding="utf-8")
        cls.base_stage = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-physical-direct-default-settings-wp955.sh"
        ).read_text(encoding="utf-8")
        cls.base_packager = (
            ROOT / "scripts/package-physical-video-handoff-wp939.sh"
        ).read_text(encoding="utf-8")
        cls.sfo = (
            ROOT
            / "config/param-openmw-wp955-single-player-direct-default-settings.xml"
        ).read_text(encoding="utf-8")
        cls.instructions = (
            ROOT / "docs/wp955-hardware-single-player-direct-default-settings-check.md"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/dependencies/wp955-physical-direct-default-settings-package.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_locks_exact_wp954_runtime_and_single_player(self) -> None:
        self.assertIn('source_work_package="WP-954"', self.stage)
        self.assertIn(
            "a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2",
            self.stage,
        )
        self.assertIn("wp954-direct-defaults.enabled", self.stage)
        self.assertIn('"physical_hardware_result": "pending"', self.stage)
        self.assertIn('b"single-player\\n"', self.base_stage)

    def test_stage_and_packager_lock_all_owner_xmb_media(self) -> None:
        for name in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(name, self.base_stage)
            self.assertIn(name, self.base_packager)
        self.assertIn('"owner_provided_branding_assets_included": True', self.base_stage)
        self.assertIn('"bethesda_game_data_included": False', self.base_stage)

    def test_sfo_is_monotonic_single_player_followup(self) -> None:
        self.assertIn("01.84", self.sfo)
        self.assertIn("OpenMW PS3 WP955 SP DIRECT DEFAULTS", self.sfo)

    def test_packager_locks_manifest_inventory_and_variant(self) -> None:
        self.assertIn(
            "aa46205fe4892954fa0e69af57f025a1398ae338ef99c18c33feabefc1cd7941",
            self.packager,
        )
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_FILES="374"', self.packager)
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES="63"', self.packager)
        self.assertIn('OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="437"', self.packager)
        self.assertIn("USRDIR/openmw/wp954-direct-defaults.enabled", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Morrowind.esm", self.base_packager)

    def test_final_package_exists_and_matches_handoff(self) -> None:
        self.assertEqual(PACKAGE.stat().st_size, 26612496)
        self.assertEqual(
            sha256_file(PACKAGE),
            "340967233201e7351b2ddac3bca11bc22396a5f6840ffcb0794c5df6a9e852cd",
        )
        self.assertIn(PACKAGE.name, self.instructions)
        self.assertIn(
            "340967233201e7351b2ddac3bca11bc22396a5f6840ffcb0794c5df6a9e852cd",
            self.instructions,
        )

    def test_report_keeps_hardware_gates_separate(self) -> None:
        package = self.report["package"]
        boundary = self.report["hardware_boundary"]
        self.assertTrue(package["all_four_owner_icons_included"])
        self.assertTrue(package["only_single_player_requested"])
        self.assertFalse(package["bethesda_game_data_included"])
        self.assertEqual(boundary["single_player_physical_start_to_cabin"], "pending_wp955")
        self.assertEqual(
            boundary["tes3mp_physical_start_to_visible_world"], "open_not_tested"
        )
        self.assertTrue(boundary["rpcs3_is_implementation_evidence_not_physical_proof"])

    def test_instructions_request_decisive_defaults_evidence(self) -> None:
        for name in (
            "openmw_ps3_wp954_defaults_settings_trace.txt",
            "openmw_ps3_wp954_parse_options_trace.txt",
            "openmw_ps3_wp954_exception.txt",
            "openmw-wp954.log",
        ):
            self.assertIn(name, self.instructions)
        self.assertIn("launch a TES3MP package afterward", self.instructions)


if __name__ == "__main__":
    unittest.main()
