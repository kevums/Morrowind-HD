from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
HEADER = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.hpp"


class Wp888GameplayPresentationTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.header = HEADER.read_text(encoding="utf-8")

    def test_trace_is_owner_diagnostic_opt_in(self) -> None:
        self.assertIn("/app_home/openmw/wp888-gameplay-motion.enabled", self.source)
        self.assertIn("mGameplayPresentationTraceRequested = false", self.source)
        self.assertIn("mGameplayPresentationTraceRequested = false", self.header)
        self.assertIn("OPENMW_PS3_GAMEPLAY_PRESENT_CONFIG", self.source)

    def test_trace_reports_periodic_successful_native_world_presentation(self) -> None:
        self.assertIn("GameplayPresentationTraceInterval = 120", self.source)
        self.assertIn("OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented", self.source)
        self.assertIn("frame_world_draws=%u", self.source)
        self.assertIn("world_draws=%u", self.source)
        self.assertIn("geometry_uploads=%u", self.source)
        self.assertIn("mFrameLifecycleStats.rejectedRequests", self.source)

    def test_disabled_path_has_no_periodic_branch_work(self) -> None:
        branch = (
            "if (mGameplayPresentationTraceRequested\n"
            "            && mFrameLifecycleStats.framesPresented"
        )
        self.assertIn(branch, self.source)


if __name__ == "__main__":
    unittest.main()
