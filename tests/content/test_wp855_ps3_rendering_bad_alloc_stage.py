import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp855-ps3-rendering-bad-alloc-stage.patch"


class Ps3RenderingBadAllocStageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_rendering_bad_alloc_is_narrowed_and_rethrown(self) -> None:
        self.assertIn("OPENMW_PS3_RENDERING_BAD_ALLOC schema=1 stage=%s", self.patch)
        self.assertIn("catch (const std::bad_alloc&)", self.patch)
        self.assertIn("throw;", self.patch)
        for stage in (
            "report_stats",
            "shader_update",
            "water_rain",
            "water_update",
            "effects_update",
            "sky_update",
            "shared_uniforms",
            "navmesh_update",
            "recast_update",
            "projection_update",
            "camera_update",
            "fog_query",
            "fog_state",
            "postprocess_state",
        ):
            self.assertIn(stage, self.patch)


if __name__ == "__main__":
    unittest.main()
