from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp795NativeWorldPresentationTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.header = (ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp").read_text(
            encoding="utf-8"
        )

    def test_trace_starts_only_after_native_world_activity(self) -> None:
        self.assertIn("requestedWorld.worldDrawsSubmitted != 0", self.source)
        self.assertIn("requestedWorld.geometryUploads != 0", self.source)
        self.assertIn("!mNativeWorldPresentationReported", self.source)

    def test_trace_spans_world_end_filter_and_flip(self) -> None:
        for status in (
            '1, "requested"',
            '2, "world_frame_ended"',
            '3, "filter_ready"',
            '4, "presented"',
        ):
            self.assertIn(status, self.source)
        for failure in (
            '2, "inactive"',
            '2, "shadow_active"',
            '3, "filter_failed"',
            '4, "flip_failed"',
        ):
            self.assertIn(failure, self.source)
        self.assertLess(
            self.source.index('2, "world_frame_ended"'),
            self.source.index('3, "filter_ready"'),
        )
        self.assertLess(
            self.source.index('3, "filter_ready"'),
            self.source.index('4, "presented"'),
        )

    def test_trace_is_durable_bounded_and_self_describing(self) -> None:
        self.assertIn(
            "/dev_hdd0/tmp/openmw_ps3_wp795_native_world_present_trace.txt",
            self.source,
        )
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1", self.source)
        for field in (
            "frames=%u",
            "presents=%u",
            "buffer=%u",
            "world_draws=%u",
            "draws=%u",
            "geometry_uploads=%u",
        ):
            self.assertIn(field, self.source)
        self.assertIn("mNativeWorldPresentationReported = true", self.source)
        self.assertGreaterEqual(
            self.source.count("mNativeWorldPresentationReported = false"), 2
        )
        self.assertIn("bool mNativeWorldPresentationReported = false;", self.header)


if __name__ == "__main__":
    unittest.main()
