from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from analyze_terrain_depth_routing_wp1300 import inspect_blend_lighting, inspect_initial_skip
from test_wp1301_weighted_terrain_audit import weighted_log


class InitialSkipAudit(unittest.TestCase):
    def test_complete_first_frame_needs_no_skip_record(self):
        complete = weighted_log() + (
            "\nOPENMW_PS3_WP1303_TERRAIN_BLEND_BRANCH_FREE schema=1 point_slots=7 dynamic_branch=0 "
            "directional_specular=1 point_specular=0 blendmap=1 vertex_alpha=1 submitted=1")
        result = inspect_initial_skip(complete)
        self.assertTrue(result["passed"])
        self.assertFalse(result["initial_skip_reproduced"])
        self.assertEqual(result["initial_skip_records"], [])
        stale = complete + "\nOPENMW_PS3_WP1304_FIRST_TERRAIN_SKIP schema=1 frame=261"
        self.assertFalse(inspect_initial_skip(stale)["checks"]["initial_skip_record_corresponds_to_census"])

    def test_existing_failure_needs_matching_initial_trace(self):
        evidence = Path(__file__).resolve().parents[2] / "reports/runtime/wp1303-terrain-blend-lighting-rpcs3-0001/TTY.log"
        if not evidence.is_file():
            self.skipTest("Local control runtime is unavailable")
        control = evidence.read_text(encoding="utf-8")
        marker = ("OPENMW_PS3_WP1304_FIRST_TERRAIN_SKIP schema=1 frame=267 main_scene=1 "
                  "main_terrain_frames_before=0 skipped_total=1 complete=1 ordinal=21 accepted=0 "
                  "resource_visited=1 resource_skipped=1 resource_status=22 backend_last_reason=0 mapping_status=0 "
                  "route=2 simple_water=0 count=3 vertices=3 geometry_name=fixture texture_name=fixture program_name=fixture")
        result = inspect_initial_skip(control + "\n" + marker)
        self.assertTrue(result["checks"]["initial_skip_record_corresponds_to_census"])
        self.assertFalse(result["passed"])
        for key, value in inspect_blend_lighting(control)["checks"].items():
            self.assertEqual(result["checks"][key], value)
        for extra in ("", marker.replace("frame=267", "frame=268"), marker.replace("complete=1", "complete=0"),
                      marker.replace("skipped_total=1", "skipped_total=2"), marker + "\n" + marker):
            self.assertFalse(inspect_initial_skip(control + "\n" + extra)["checks"]["initial_skip_record_corresponds_to_census"])

    def test_state_trace_may_disprove_hypothesis_but_must_be_complete_and_bounded(self):
        check = "frame_state_failure_trace_bounded_and_complete"
        self.assertTrue(inspect_initial_skip("")["checks"][check])
        row = ("OPENMW_PS3_WP1304_FRAME_STATE_REJECTION schema=1 sample=1 frame=267 cause=state_locked "
               "old_ambient=1,1,1,1 new_ambient=1,1,1,1 old_fog=0,0,0,1,10000,0 new_fog=0,0,0,1,4096,0.001 "
               "old_shadow=1,0,1,1 new_shadow=1,0,1,1")
        self.assertTrue(inspect_initial_skip(row)["checks"][check])
        for changed in (row.replace("old_ambient=1,1,1,1", "old_ambient=1,1,1"),
                        row.replace("sample=1", "sample=2"), row.replace("cause=state_locked", "cause=unknown"),
                        "\n".join(row.replace("sample=1", f"sample={i}") for i in range(1, 10))):
            self.assertFalse(inspect_initial_skip(changed)["checks"][check])


if __name__ == "__main__":
    unittest.main()
