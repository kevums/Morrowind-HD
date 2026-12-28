import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1218-ps3-distant-model-radius-cache.patch").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-distant-model-radius-cache-wp1218.sh").read_text(
    encoding="utf-8"
)
PACKAGE = (ROOT / "scripts/package-openmw-distant-model-radius-cache-nativepack-wp1218.sh").read_text(
    encoding="utf-8"
)
STAGE = (ROOT / "scripts/stage-distant-model-radius-cache-rpcs3-wp1218.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-distant-model-radius-cache-rpcs3-wp1218.ps1").read_text(encoding="utf-8")


class DistantModelRadiusCacheTests(unittest.TestCase):
    def test_cache_is_ps3_distant_only(self):
        self.assertIn("#if defined(OPENMW_PS3_BOUNDED_OBJECT_PAGING)", PATCH)
        self.assertIn("if (!activeGrid)", PATCH)
        self.assertIn("Ps3ResolvedModelCacheEntry", PATCH)
        self.assertIn("mHasRadius", PATCH)

    def test_early_reject_is_exact_and_populates_ref_cache(self):
        self.assertIn("cachedRadius2 < dSqr * minSize * minSize", PATCH)
        self.assertIn("mSizeCache[refNum] = cachedRadius2", PATCH)
        self.assertIn("++ps3ModelRadiusEarlyRejects", PATCH)

    def test_miss_uses_original_template_and_bound(self):
        self.assertIn("mSceneManager->getTemplate(model, false)", PATCH)
        self.assertIn("cnode->getBound().radius2()", PATCH)
        self.assertIn("found->second.mRadius2 = modelRadius2", PATCH)
        self.assertIn("found->second.mHasRadius = true", PATCH)

    def test_policy_and_coverage_are_unchanged(self):
        self.assertIn("candidate_set=unchanged", PATCH)
        self.assertNotIn("ps3ObjectChunkBudget(float size)\n-", PATCH)
        self.assertIn("WP1217_OBJECT_CHUNK_TIMING", BUILD)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("WP1218_MODEL_RADIUS_CACHE_CHUNK schema=2", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)
        self.assertIn("template_requests_avoided", RUN)
        self.assertIn("accepted -eq 108", RUN)
        self.assertIn("performance_improved", RUN)


if __name__ == "__main__":
    unittest.main()
