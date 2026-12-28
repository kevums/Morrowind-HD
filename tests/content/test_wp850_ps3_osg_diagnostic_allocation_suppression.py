import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp850-ps3-osg-diagnostic-allocation-suppression.patch"
)


class Ps3OsgDiagnosticAllocationSuppressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_ps3_suppresses_redundant_osg_warning_allocations(self) -> None:
        self.assertIn("osg::setNotifyLevel(osg::FATAL);", self.patch)
        self.assertIn(
            "setCheckForGLErrors(osg::State::NEVER_CHECK_GL_ERRORS)",
            self.patch,
        )
        self.assertGreaterEqual(self.patch.count("defined(__PSL1GHT__)"), 4)

    def test_world_bad_alloc_is_narrowed_without_swallowing_it(self) -> None:
        self.assertIn("OPENMW_PS3_WORLD_BAD_ALLOC schema=1 stage=%s", self.patch)
        self.assertIn("catch (const std::bad_alloc&)", self.patch)
        self.assertIn("throw;", self.patch)
        for stage in (
            "weather",
            "navigator",
            "player",
            "physics_debug",
            "scene",
            "rendering",
            "sound_listener",
            "spell_preload",
            "cell_loaded_wait",
        ):
            self.assertIn(f'OPENMW_PS3_WORLD_STAGE("{stage}")', self.patch)


if __name__ == "__main__":
    unittest.main()
