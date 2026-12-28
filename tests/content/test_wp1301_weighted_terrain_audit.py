import unittest

from test_wp1300_terrain_routing_audit import AUDIT, log


def weighted_log():
    return log().replace("terrain_base=10", "terrain_base=10 terrain_weighted_base=10") + (
        "\nOPENMW_PS3_WP1301_WEIGHTED_TERRAIN_BASE schema=1 enabled=1 blendmap_unit=1 "
        "src=src_alpha dst=zero depth=lequal legacy_opaque_override=0")


class WeightedTerrainAudit(unittest.TestCase):
    def test_complete_weighted_fixture(self):
        self.assertTrue(AUDIT.inspect_weighted_base(weighted_log())["passed"])

    def test_previous_unweighted_submission_success_is_insufficient(self):
        self.assertFalse(AUDIT.inspect_weighted_base(log())["passed"])

    def test_partial_missing_or_extra_weighted_base_fails(self):
        for replacement in ("terrain_weighted_base=9", "", "terrain_weighted_base=11"):
            changed = weighted_log().replace("terrain_weighted_base=10", replacement, 1)
            self.assertFalse(AUDIT.inspect_weighted_base(changed)["checks"]
                             ["ten_weighted_base_draws_replace_unweighted_base"])

    def test_incorrect_source_blend_or_depth_fails(self):
        for old, new in (("dst=zero", "dst=one"), ("depth=lequal", "depth=equal"),
                         ("legacy_opaque_override=0", "legacy_opaque_override=1")):
            self.assertFalse(AUDIT.inspect_weighted_base(weighted_log().replace(old, new))["checks"]
                             ["weighted_base_source_contract"])


if __name__ == "__main__":
    unittest.main()
