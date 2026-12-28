import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp870-ps3-deferred-music-stream-floor.patch"
)


class Ps3DeferredMusicStreamFloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_ps3_stream_queue_is_halved_without_changing_desktop_queue(self) -> None:
        self.assertIn("std::array<ALuint, 3> mBuffers", self.patch)
        self.assertIn("std::array<ALuint, 6> mBuffers", self.patch)
        self.assertIn("Three 125 ms buffers", self.patch)
        self.assertIn("OPENMW_PS3_AUDIO_STREAM_CONFIG", self.patch)

    def test_empty_music_start_is_deferred_past_same_frame_camera_setup(self) -> None:
        self.assertIn("mMusicStartDeferred = true", self.patch)
        self.assertIn("stage=queued", self.patch)
        self.assertIn("stage=deferred", self.patch)
        self.assertIn("stage=opening", self.patch)
        self.assertIn("Let that persistent first-person setup claim memory first", self.patch)

    def test_camera_view_change_has_allocation_free_substage_evidence(self) -> None:
        self.assertIn("stage=begin mode=first_person", self.patch)
        self.assertIn("stage=animation_ready mode=first_person", self.patch)
        self.assertIn("stage=tracking_node_ready mode=first_person", self.patch)
        self.assertIn("OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=complete", self.patch)

    def test_desktop_behavior_remains_upstream(self) -> None:
        self.assertIn("#else\n             streamMusicFull(filename);", self.patch)
        self.assertIn("#ifdef __PSL1GHT__", self.patch)


if __name__ == "__main__":
    unittest.main()
