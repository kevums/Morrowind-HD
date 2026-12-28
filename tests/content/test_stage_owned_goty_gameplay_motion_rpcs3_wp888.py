from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_owned_goty_gameplay_motion_rpcs3_wp888 as stage_wp888
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860


class StageOwnedGotyGameplayMotionRpcs3Wp888Test(unittest.TestCase):
    def test_candidate_pins_v167_and_motion_contract(self) -> None:
        self.assertEqual(
            stage_wp888.EXPECTED_EBOOT_SHA256,
            "12dcfca7c52a54a7919ad498b1caead557f992386d95750b025c86703c2c44d5",
        )
        self.assertEqual(stage_wp888.THIRD_PERSON_DELAY_SECONDS, 5.0)
        self.assertEqual(stage_wp888.MOVEMENT_DELAY_SECONDS, 8.0)
        self.assertEqual(stage_wp888.MOVEMENT_DURATION_SECONDS, 0.5)

    def test_camera_automation_drives_controls_without_teleporting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            script = stage / stage_wp860.CAMERA_SCRIPT
            script.parent.mkdir(parents=True)
            script.write_text(
                stage_wp860.VANITY_DELAY_SOURCE
                + "\n"
                + stage_wp860.ON_FRAME_SOURCE
                + "end\n",
                encoding="utf-8",
            )
            stage_wp860.configure_unattended_camera(
                stage,
                5.0,
                force_player_movement_after_seconds=8.0,
                force_player_movement_duration_seconds=2.0,
            )
            text = script.read_text(encoding="utf-8")

        self.assertIn("self.controls.movement = 1", text)
        self.assertIn("self.controls.run = true", text)
        self.assertIn("OPENMW_PS3_GAMEPLAY_MOTION", text)
        self.assertIn("displacement=%.6f", text)
        self.assertIn("max_distance=%.6f", text)
        self.assertNotIn("setPosition", text)
        self.assertNotIn("teleport", text.casefold())

    def test_movement_window_validation_is_strict(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            script = stage / stage_wp860.CAMERA_SCRIPT
            script.parent.mkdir(parents=True)
            script.write_text(
                stage_wp860.VANITY_DELAY_SOURCE + "\n" + stage_wp860.ON_FRAME_SOURCE,
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "must start after"):
                stage_wp860.configure_unattended_camera(
                    stage,
                    5.0,
                    force_player_movement_after_seconds=5.0,
                    force_player_movement_duration_seconds=2.0,
                )
            with self.assertRaisesRegex(ValueError, "duration must be positive"):
                stage_wp860.configure_unattended_camera(
                    stage,
                    5.0,
                    force_player_movement_after_seconds=8.0,
                    force_player_movement_duration_seconds=0.0,
                )


if __name__ == "__main__":
    unittest.main()
