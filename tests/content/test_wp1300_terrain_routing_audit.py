import importlib.util
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location("routing", TOOLS / "analyze_terrain_depth_routing_wp1300.py")
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def log():
    rows = [f"OPENMW_PS3_WP1298_RENDER_PASS schema=2 sample={i} frame={260+i} active=1 perspective=1 "
            "camera_name=SceneCam main_scene=1 target=0 far=4096 terrain_base=10 terrain_blend=21 "
            "water=1 sky=3 other=10 emitted=45 submitted=45 skipped=0 rejected=3 finish_ok=1"
            for i in range(1, 17)]
    rows += ["OPENMW_PS3_WP1298_NEARBY_READBACK schema=1 frame=268 main_terrain_frames=8 captured=1",
             "OPENMW_PS3_WP1300_TERRAIN_TEXTURE_ROUTE schema=1 frame=262 source_mask=0x8003 native_mask=0x3 depth_unit=15",
             "OPENMW_PS3_WP1299_REJECTED_LEAF schema=1 detail=1 frame=262 reason=6"]
    return "\n".join(rows)


class TerrainRoutingAudit(unittest.TestCase):
    def test_complete_fixture(self):
        self.assertTrue(AUDIT.inspect_routing(log())["passed"])

    def test_missing_layers_fail_even_with_valid_capture(self):
        result = AUDIT.inspect_routing(log().replace("terrain_blend=21", "terrain_blend=0"))
        self.assertFalse(result["checks"]["all_twenty_one_blend_draws_submitted"])

    def test_missing_categories_or_new_skips_fail(self):
        for old, new in (("water=1", "water=0"), ("skipped=0", "skipped=1"), ("rejected=3", "rejected=24")):
            self.assertFalse(AUDIT.inspect_routing(log().replace(old, new))["passed"])

    def test_route_must_match_exact_declared_global_and_main_frame(self):
        for old, new in (("source_mask=0x8003", "source_mask=0x8007"), ("depth_unit=15", "depth_unit=64"),
                         ("native_mask=0x3", "native_mask=0x8003"), ("frame=262 source_mask", "frame=999 source_mask")):
            self.assertFalse(AUDIT.inspect_routing(log().replace(old, new))["checks"]["bounded_valid_depth_routes"])

    def test_old_cabin_detail_budget_is_not_exterior_trace(self):
        self.assertFalse(AUDIT.inspect_routing(log().replace("detail=1 frame=262", "detail=1 frame=154"))
                         ["checks"]["rejection_details_after_terrain_readiness"])

    def test_extra_unit_rejection_and_missing_samples_fail(self):
        rejected = log() + "\nOPENMW_PS3_WP1298_RENDER_REJECTION schema=1 sample=1 reason=18 count=1"
        self.assertFalse(AUDIT.inspect_routing(rejected)["checks"]["no_extra_texture_unit_rejections"])
        self.assertFalse(AUDIT.inspect_routing(log().replace("frame=276", "frame=275"))
                         ["checks"]["sixteen_distinct_main_frames"])


if __name__ == "__main__":
    unittest.main()
