from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860
import stage_owned_goty_third_person_rpcs3_wp875 as stage_wp875


class StageOwnedGotyThirdPersonRpcs3Wp875Test(unittest.TestCase):
    def test_candidate_uses_the_exact_lean_compact_quaternion_key_eboot(self) -> None:
        self.assertEqual(
            stage_wp875.EXPECTED_EBOOT_SHA256,
            "5ed9435b61adafc1e67785b9e49b1e3cced1ed2a4f872ca16f03c2dbca251686",
        )
        self.assertIn(
            "wp887-v1.66-lean-compact-quaternion-keys-rpcs3",
            stage_wp875.DEFAULT_SOURCE_STAGE.as_posix(),
        )
        self.assertEqual(stage_wp875.THIRD_PERSON_DELAY_SECONDS, 5.0)
        self.assertIn("no-sound=false", stage_wp875.CONFIG_SUFFIX)
        self.assertIn(stage_wp875.CONFIG_MARKER, stage_wp875.CONFIG_SUFFIX)

    def test_camera_automation_uses_the_manual_release_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            script = stage / stage_wp860.CAMERA_SCRIPT
            script.parent.mkdir(parents=True)
            script.write_text(
                stage_wp860.CAMERA_REQUIRE_SOURCE
                + "\n"
                + stage_wp860.VANITY_DELAY_SOURCE
                + "\n\n"
                + stage_wp860.ON_FRAME_SOURCE
                + "    updateIdleTimer(dt)\nend\n",
                encoding="utf-8",
            )
            stage_wp860.configure_unattended_camera(stage, 5.0, 1.0, 2.0)
            text = script.read_text(encoding="utf-8")

        self.assertIn(stage_wp860.VANITY_DELAY_UNATTENDED, text)
        self.assertIn(stage_wp860.AMBIENT_REQUIRE_UNATTENDED, text)
        self.assertIn("local ps3ThirdPersonDelay = 5", text)
        self.assertIn("local ps3ThirdPersonMusicSuspendStart = 4", text)
        self.assertIn("local ps3ThirdPersonMusicSuspendEnd = 7", text)
        self.assertIn("ambient.stopMusic()", text)
        self.assertIn("stage=music_suspended", text)
        self.assertIn("third_person.standingPreview = false", text)
        self.assertIn("primaryMode = MODE.ThirdPerson", text)
        self.assertIn("camera.setMode(primaryMode)", text)
        self.assertIn("OPENMW_PS3_CAMERA_AUTOMATION", text)

    def test_non_positive_automation_delay_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            script = stage / stage_wp860.CAMERA_SCRIPT
            script.parent.mkdir(parents=True)
            script.write_text(
                stage_wp860.VANITY_DELAY_SOURCE + "\n" + stage_wp860.ON_FRAME_SOURCE,
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "delay must be positive"):
                stage_wp860.configure_unattended_camera(stage, 0)

    def test_music_suspension_window_is_validated(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            script = stage / stage_wp860.CAMERA_SCRIPT
            script.parent.mkdir(parents=True)
            script.write_text(
                stage_wp860.CAMERA_REQUIRE_SOURCE
                + "\n"
                + stage_wp860.VANITY_DELAY_SOURCE
                + "\n"
                + stage_wp860.ON_FRAME_SOURCE,
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "must start after gameplay"):
                stage_wp860.configure_unattended_camera(stage, 5.0, 5.0, 1.0)


if __name__ == "__main__":
    unittest.main()
