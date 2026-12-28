from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from analyze_terrain_depth_routing_wp1300 import inspect_blend_lighting, inspect_weighted_base


class BlendLightingAudit(unittest.TestCase):
    def test_lighting_marker_never_overrides_failed_weighted_gates(self):
        marker = ("OPENMW_PS3_WP1303_TERRAIN_BLEND_BRANCH_FREE schema=1 point_slots=7 dynamic_branch=0 "
                  "directional_specular=1 point_specular=0 blendmap=1 vertex_alpha=1 submitted=1")
        result = inspect_blend_lighting(marker)
        self.assertTrue(result["checks"]["branch_free_blend_submission_contract"])
        self.assertFalse(result["passed"])
        for key, value in inspect_weighted_base(marker)["checks"].items():
            self.assertEqual(result["checks"][key], value)
        for text in ("", marker + "\n" + marker, marker.replace("dynamic_branch=0", "dynamic_branch=1"),
                     marker.replace("blendmap=1", "blendmap=0"), marker.replace("vertex_alpha=1", "vertex_alpha=0"),
                     marker.replace("submitted=1", "submitted=0")):
            self.assertFalse(inspect_blend_lighting(text)["checks"]["branch_free_blend_submission_contract"])


if __name__ == "__main__":
    unittest.main()
