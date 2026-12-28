from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp1055-ps3-low-memory-music-deferral.patch"
)
BASELINE_TTY = (
    ROOT
    / "reports"
    / "runtime"
    / "wp1055-owned-goty-canonical-race-traversal-rpcs3-0012"
    / "TTY.log"
)


class LowMemoryMusicDeferralTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_exhausts_gui_memory_after_music_resume(self) -> None:
        self.assertIn("OPENMW_PS3_EXTERIOR_MUSIC_RESUME", self.baseline)
        self.assertIn(
            "Failed to load audio from sound/fx/envrn/dockcreak.wav: std::bad_alloc",
            self.baseline,
        )
        self.assertIn(
            "Error: Failed to create chargen window: std::bad_alloc",
            self.baseline,
        )

    def test_music_start_preserves_eight_mib_system_reserve(self) -> None:
        self.assertIn(
            "sPs3MusicStartReserveBytes\n+            = 8u * 1024u * 1024u",
            self.overlay,
        )
        self.assertIn("OPENMW_PS3_MUSIC_MEMORY_POLICY schema=1 result=defer", self.overlay)
        self.assertIn("OPENMW_PS3_MUSIC_MEMORY_POLICY schema=1 result=start", self.overlay)

    def test_low_memory_retry_is_bounded_to_half_a_hertz(self) -> None:
        self.assertIn("sPs3MusicRetrySeconds = 2.0f", self.overlay)
        self.assertIn("mPs3MusicRetrySeconds -= duration", self.overlay)
        self.assertIn("if (mPs3MusicRetrySeconds > 0.0f)", self.overlay)
        self.assertIn("mPs3MusicDeferReported", self.overlay)

    def test_repeated_playlist_request_does_not_reset_retry_or_reallocate(self) -> None:
        guard = "if (!mMusicStartDeferred)"
        self.assertIn(guard, self.overlay)
        guarded_body = self.overlay.split(guard, maxsplit=1)[1].split(
            "else if", maxsplit=1
        )[0]
        self.assertIn("mNextMusic = filename", guarded_body)
        self.assertIn("mPs3MusicRetrySeconds = 0.0f", guarded_body)
        self.assertIn("OPENMW_PS3_MUSIC_START schema=1 stage=queued", guarded_body)

    def test_scripted_music_can_replace_pending_normal_track_without_reset(self) -> None:
        override = self.overlay.split("else if", maxsplit=1)[1].split(
            "#else", maxsplit=1
        )[0]
        self.assertIn("mMusicType == MusicType::MWScript", override)
        self.assertIn("mNextMusic = filename", override)
        self.assertNotIn("mPs3MusicRetrySeconds", override)
        self.assertNotIn("OPENMW_PS3_MUSIC_START", override)


if __name__ == "__main__":
    unittest.main()
