from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / (
    "artifacts/updates/wp939-v1.75-single-player-video-handoff/"
    "openmw-ps3-wp939-v1.75-single-player-video-handoff-update.gnpdrm.pkg"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Wp939PhysicalSinglePlayerPackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-physical-video-handoff-wp939.sh"
        ).read_text(encoding="utf-8")
        cls.sfo = (
            ROOT / "config/param-openmw-wp939-single-player-video-handoff.xml"
        ).read_text(encoding="utf-8")
        cls.instructions = (
            ROOT / "docs/wp939-hardware-single-player-video-handoff-check.md"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/dependencies/wp939-physical-single-player-video-handoff-package.json"
            ).read_text(encoding="utf-8")
        )

    def test_stage_locks_repaired_runtime_and_explicit_single_player(self) -> None:
        self.assertIn("f332329", self.stage)
        self.assertIn(
            "f3f4fbd0d138b89ca89981c49c1ab6a03b984d122dd8b095bde05188fcbf4ed7",
            self.stage,
        )
        self.assertIn('b"single-player\\n"', self.stage)
        self.assertIn("openmw_ps3_wp938_video_transition_trace.txt", self.stage)

    def test_stage_hash_locks_all_owner_xmb_media(self) -> None:
        for name in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(name, self.stage)
        self.assertIn('"owner_provided_branding_assets_included": True', self.stage)
        self.assertIn('"bethesda_game_data_included": False', self.stage)

    def test_sfo_is_monotonic_single_player_followup(self) -> None:
        self.assertIn("01.75", self.sfo)
        self.assertIn("OpenMW PS3 WP939 SP VIDEO HANDOFF", self.sfo)

    def test_packager_locks_manifest_inventory_and_no_game_data(self) -> None:
        self.assertIn(
            "0f0e6cbb59c2437d42cb73dae69920073013f599d856390382bb080e150ac40a",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_PHYSICAL_EXPECTED_FILES:-373", self.packager)
        self.assertIn("OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES:-63", self.packager)
        self.assertIn("OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS:-436", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Morrowind.esm", self.packager)

    def test_final_package_exists_and_matches_handoff(self) -> None:
        self.assertEqual(PACKAGE.stat().st_size, 26605888)
        self.assertEqual(
            sha256_file(PACKAGE),
            "2fa6625d1251e1bd044e8ad39bc6c75d7ed30ce0f6fdcc0d378e89d6ac347d69",
        )
        self.assertIn(PACKAGE.name, self.instructions)
        self.assertIn(
            "2fa6625d1251e1bd044e8ad39bc6c75d7ed30ce0f6fdcc0d378e89d6ac347d69",
            self.instructions,
        )

    def test_report_keeps_hardware_gates_separate(self) -> None:
        boundary = self.report["hardware_boundary"]
        self.assertEqual(
            boundary["single_player_physical_start_to_visible_world"],
            "open_wp939_failed_at_target_confirm",
        )
        self.assertEqual(self.report["physical_result"]["failed_phase"], "target_confirm")
        self.assertEqual(self.report["physical_result"]["video_configure_result"], 0)
        self.assertEqual(
            self.report["physical_result"]["display_buffer_registration_result"], 0
        )
        self.assertFalse(boundary["wp935_tes3mp_tested"])
        self.assertEqual(
            boundary["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertTrue(boundary["only_wp939_requested_for_this_iteration"])

    def test_instructions_request_both_decisive_traces(self) -> None:
        self.assertIn("openmw_ps3_wp936_rsx_init_trace.txt", self.instructions)
        self.assertIn("openmw_ps3_wp938_video_transition_trace.txt", self.instructions)
        self.assertIn("Do not launch a TES3MP package afterward", self.instructions)


if __name__ == "__main__":
    unittest.main()
