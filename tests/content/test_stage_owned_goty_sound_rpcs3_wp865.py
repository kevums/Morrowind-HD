from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_owned_goty_sound_rpcs3_wp865 as stage_wp865


class StageOwnedGotySoundRpcs3Wp865Test(unittest.TestCase):
    def test_candidate_changes_only_the_intended_runtime_audio_policy(self) -> None:
        self.assertIn(stage_wp865.CONFIG_MARKER, stage_wp865.CONFIG_SUFFIX)
        self.assertIn("no-sound=false", stage_wp865.CONFIG_SUFFIX)
        self.assertNotIn("no-sound=true", stage_wp865.CONFIG_SUFFIX)
        self.assertIn("OpenMW PS3 WP870", stage_wp865.CONFIG_SUFFIX)
        self.assertIn("device = PS3 System Audio", stage_wp865.PS3_SOUND_FLOOR_SETTINGS)
        self.assertIn("buffer cache min = 1", stage_wp865.PS3_SOUND_FLOOR_SETTINGS)
        self.assertIn("buffer cache max = 1", stage_wp865.PS3_SOUND_FLOOR_SETTINGS)
        self.assertIn("hrtf enable = 0", stage_wp865.PS3_SOUND_FLOOR_SETTINGS)

    def test_candidate_requires_exact_wp870_stream_floor_executable(self) -> None:
        self.assertEqual(
            stage_wp865.EXPECTED_EBOOT_SHA256,
            "33144f944bafac960c6b9c2b8ab5293085725960b60d579931ac960ec2e0f0d5",
        )
        self.assertIn(
            "wp870-v1.54-deferred-music-stream-floor-rpcs3",
            stage_wp865.DEFAULT_SOURCE_STAGE.as_posix(),
        )
        source = Path(stage_wp865.__file__).read_text(encoding="utf-8")
        self.assertIn('"openal_source_budget": 16', source)
        self.assertIn('"openal_initial_voice_budget": 8', source)
        self.assertIn('"openal_voice_growth_block": 8', source)
        self.assertIn('"openal_efx_enabled": False', source)
        self.assertIn('"camera_tracking_path_preallocated_nodes": 16', source)
        self.assertIn('"music_start_deferred_sound_updates": 1', source)
        self.assertIn('"openal_stream_buffer_count": 3', source)
        self.assertIn('"openal_stream_queue_milliseconds": 375', source)
        self.assertIn("disable_idle_vanity=True", source)
        self.assertIn('"unattended_vanity_transition_enabled": False', source)
        self.assertIn('"manual_camera_mode_switch_enabled": True', source)

    def test_unattended_vanity_override_preserves_manual_pov_logic(self) -> None:
        self.assertEqual(
            stage_wp865.stage_wp860.VANITY_DELAY_SOURCE,
            "local vanityDelay = core.getGMST('fVanityDelay')",
        )
        self.assertIn("math.huge", stage_wp865.stage_wp860.VANITY_DELAY_UNATTENDED)
        self.assertIn("manual POV remains enabled", stage_wp865.stage_wp860.VANITY_DELAY_UNATTENDED)


if __name__ == "__main__":
    unittest.main()
