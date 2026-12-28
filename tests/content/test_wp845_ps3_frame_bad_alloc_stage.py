import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp845-ps3-frame-bad-alloc-stage.patch"


class Ps3FrameBadAllocStageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_bad_alloc_has_a_ps3_stage_marker(self) -> None:
        self.assertIn("catch (const std::bad_alloc& e)", self.patch)
        self.assertIn("OPENMW_PS3_FRAME_BAD_ALLOC schema=1", self.patch)
        for stage in (
            "input",
            "sound",
            "lua_sync",
            "state",
            "scripts",
            "mechanics",
            "ps3_gameplay_input",
            "physics",
            "world",
            "tes3mp",
            "gui",
        ):
            self.assertIn(f'ps3FrameStage = "{stage}";', self.patch)

    def test_existing_exception_reporting_is_preserved(self) -> None:
        self.assertIn("catch (const std::exception& e)", self.patch)
        self.assertGreaterEqual(
            self.patch.count('Log(Debug::Error) << "Error in frame: " << e.what();'),
            2,
        )


if __name__ == "__main__":
    unittest.main()
