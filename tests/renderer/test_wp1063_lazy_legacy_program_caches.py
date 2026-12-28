import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"


class Wp1063LazyLegacyProgramCachesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = BRIDGE.read_text(encoding="utf-8")

    def test_legacy_probes_share_one_nothrow_lazy_cache(self):
        self.assertIn(
            "ProgramPermutationCache* wp1063LegacyDiagnosticProgramCache()",
            self.source,
        )
        self.assertIn("new (std::nothrow) ProgramPermutationCache", self.source)
        self.assertEqual(
            self.source.count("wp1063LegacyDiagnosticProgramCache();"), 3
        )

    def test_large_function_local_cache_objects_are_gone(self):
        self.assertNotIn(
            "static ProgramPermutationCache DiagnosticProgramCache", self.source
        )
        self.assertNotIn(
            "static ProgramPermutationCache diagnosticProgramCache", self.source
        )
        self.assertNotIn("static ProgramPermutationCache programCache", self.source)

    def test_all_three_legacy_probes_remain_sentinel_gated(self):
        sky_gate = self.source.index("!wp999SkyLeafContractEnabled()")
        sky_cache = self.source.index(
            "wp1063LegacyDiagnosticProgramCache();", sky_gate
        )
        self.assertLess(sky_gate, sky_cache)

        terrain_gate = self.source.index("!wp974TerrainBlendCensusEnabled()")
        terrain_cache = self.source.index(
            "wp1063LegacyDiagnosticProgramCache();", terrain_gate
        )
        self.assertLess(terrain_gate, terrain_cache)

        deep_gate = self.source.index("if (!enabled || layerOrdinal == 0)")
        deep_cache = self.source.index(
            "wp1063LegacyDiagnosticProgramCache();", deep_gate
        )
        self.assertLess(deep_gate, deep_cache)

    def test_no_render_or_content_suppression_added(self):
        helper_start = self.source.index(
            "ProgramPermutationCache* wp1063LegacyDiagnosticProgramCache()"
        )
        helper_end = self.source.index(
            "constexpr const char* Wp999SkyLeafContractSentinelPath", helper_start
        )
        helper = self.source[helper_start:helper_end]
        self.assertNotIn("suppress", helper.lower())
        self.assertNotIn("retire", helper.lower())
        self.assertNotIn("setNodeMask", helper)


if __name__ == "__main__":
    unittest.main()
