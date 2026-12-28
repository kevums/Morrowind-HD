from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / (
    "artifacts/updates/wp937-v1.74-single-player-rsx-fix/"
    "openmw-ps3-wp937-v1.74-single-player-rsx-fix-update.gnpdrm.pkg"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Wp937PhysicalSinglePlayerPackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (ROOT / "tools/stage_physical_rsx_init_fix_wp937.py").read_text(
            encoding="utf-8"
        )
        cls.packager = (
            ROOT / "scripts/package-physical-rsx-init-fix-wp937.sh"
        ).read_text(encoding="utf-8")
        cls.sfo = (
            ROOT / "config/param-openmw-wp937-single-player-rsx-fix.xml"
        ).read_text(encoding="utf-8")
        cls.instructions = (
            ROOT / "docs/wp937-hardware-single-player-rsx-fix-check.md"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/dependencies/wp937-physical-single-player-rsx-fix-package.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_locks_repaired_runtime_and_explicit_single_player(self) -> None:
        self.assertIn("15ceca4", self.stage)
        self.assertIn(
            "f94e77a2c27b1595d86ba5d2a1f3fae5d7e7a224bb98829b021175eca17d48f5",
            self.stage,
        )
        self.assertIn('b"single-player\\n"', self.stage)
        self.assertIn('"mono_local_rsx_bytes_avoided": 14745600', self.stage)

    def test_stage_hash_locks_all_owner_xmb_media(self) -> None:
        for name in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(name, self.stage)
        self.assertIn('"owner_provided_branding_assets_included": True', self.stage)
        self.assertIn('"bethesda_game_data_included": False', self.stage)

    def test_sfo_is_monotonic_single_player_followup(self) -> None:
        self.assertIn("01.74", self.sfo)
        self.assertIn("OpenMW PS3 WP937 SP RSX FIX", self.sfo)

    def test_packager_locks_manifest_inventory_and_no_game_data(self) -> None:
        self.assertIn(
            "5690a8a927d46f3168b64c14076b803a4fb4e735c767f9c6c22db8c63fcdd487",
            self.packager,
        )
        self.assertIn("expected_files=373", self.packager)
        self.assertIn("expected_directories=63", self.packager)
        self.assertIn("expected_items=436", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Morrowind.esm", self.packager)
        self.assertIn("--expected-path /USRDIR/openmw/session-mode.txt", self.packager)

    def test_final_package_exists_and_matches_handoff(self) -> None:
        self.assertEqual(PACKAGE.stat().st_size, 26607808)
        self.assertEqual(
            sha256_file(PACKAGE),
            "d96261ca39bf3275823320eb08e5c84cb2d211dc885c9cf59871864c87d161e8",
        )
        self.assertIn(PACKAGE.name, self.instructions)
        self.assertIn(
            "d96261ca39bf3275823320eb08e5c84cb2d211dc885c9cf59871864c87d161e8",
            self.instructions,
        )

    def test_report_keeps_hardware_gates_separate(self) -> None:
        boundary = self.report["hardware_boundary"]
        self.assertEqual(
            boundary["single_player_physical_start_to_visible_world"],
            "failed_wp937_video_configure_returned_to_xmb",
        )
        self.assertFalse(boundary["wp935_tes3mp_tested"])
        self.assertEqual(
            boundary["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertTrue(boundary["only_wp937_requested_for_this_iteration"])

    def test_instructions_request_new_trace_on_failure(self) -> None:
        self.assertIn("openmw_ps3_wp936_rsx_init_trace.txt", self.instructions)
        self.assertIn("Do not launch WP935 afterward", self.instructions)


if __name__ == "__main__":
    unittest.main()
