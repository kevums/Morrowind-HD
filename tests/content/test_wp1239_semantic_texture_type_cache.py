import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1239-ps3-semantic-texture-type-cache.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-semantic-texture-type-cache-wp1239.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-semantic-texture-type-cache-nativepack-wp1239.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-semantic-texture-type-cache-rpcs3-wp1239.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-semantic-texture-type-cache-rpcs3-wp1239.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1239-semantic-texture-type-cache.json").read_text(encoding="utf-8"))


class SemanticTextureTypeCacheTests(unittest.TestCase):
    def test_cache_is_ps3_only_and_covers_known_semantics(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        for name in (
            "diffuseMap",
            "normalMap",
            "emissiveMap",
            "darkMap",
            "bumpMap",
            "detailMap",
            "decalMap",
            "glossMap",
            "envMap",
        ):
            self.assertIn(name, PATCH)

    def test_unknown_names_keep_generic_fallback(self):
        self.assertIn("new SceneUtil::TextureType(name)", PATCH)
        self.assertIn("return shareAttribute(textureType)", PATCH)

    def test_candidate_does_not_share_mutable_texture_objects(self):
        self.assertNotIn("shareTexture2D", PATCH)
        self.assertNotIn("static osg::ref_ptr<osg::Texture2D>", PATCH)
        self.assertNotIn("setWrap(osg::Texture::WRAP_S, true", PATCH)

    def test_build_matches_wp1231_control_instrumentation(self):
        self.assertIn("wp1228_applied", BUILD)
        self.assertIn("wp1231_timing_applied", BUILD)
        self.assertIn("OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1", BUILD)
        self.assertIn("prebuffer_bytes=%u", BUILD)
        self.assertIn("nativepack-v2", BUILD)

    def test_native_pack_and_stage_are_identity_pinned(self):
        self.assertIn("063d6f3dd913f0095c53502dfe579fb955b3c8ff8cf3ba54abb7a24e8105b0ac", PACKAGE)
        self.assertIn("280cf8", PACKAGE)
        expected = "ebff583738948bc47427e0ae52f4c05476b366f2cdee148cee3e6e2fab9a8f43"
        self.assertIn(expected, STAGE)
        self.assertIn(expected, RUN)

    def test_runner_gates_cache_and_full_prebuffer_population(self):
        self.assertIn("$cacheMarkers.Count -eq 1", RUN)
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$prebuffered.Count -eq 42", RUN)
        self.assertIn("$correctnessGate -and $prebufferGate -and $cacheGate", RUN)

    def test_report_accepts_targeted_graph_improvement(self):
        self.assertEqual(REPORT["decision"], "accepted")
        self.assertEqual(REPORT["candidate_medians_microseconds"]["graph"], 74652)
        self.assertEqual(REPORT["control"]["graph_microseconds"], 77864)
        self.assertEqual(REPORT["median_change_percent"]["graph_reduction"], 4.13)
        self.assertTrue(REPORT["production_overlay_applied_to_active_source"])

    def test_report_preserves_correctness_and_hardware_boundaries(self):
        self.assertEqual(REPORT["correctness"]["runs_passed"], 3)
        self.assertTrue(REPORT["correctness"]["memory_floor_passed"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("not physical-PS3 frame-rate claims", REPORT["measurement_boundary"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
