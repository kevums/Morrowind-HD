import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1228-ps3-image-load-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-image-load-phase-timing-wp1228.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-image-load-phase-timing-nativepack-wp1228.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-image-load-phase-timing-rpcs3-wp1228.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-image-load-phase-timing-rpcs3-wp1228.ps1").read_text(encoding="utf-8")


class ImageLoadPhaseTimingTests(unittest.TestCase):
    def test_probe_is_ps3_only_and_uses_existing_bounded_sample(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1", PATCH)
        self.assertIn("ps3DistantSample", PATCH)

    def test_image_pipeline_is_split_without_extra_cache_lookup(self):
        for field in (
            "path_us=%llu", "manager_us=%llu", "cache_lookup_us=%llu", "vfs_open_us=%llu",
            "reader_setup_us=%llu", "decode_us=%llu", "post_us=%llu", "cache_insert_us=%llu",
            "residual_us=%llu",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("ps3ImageTiming.mCacheHit", PATCH)
        self.assertIn("mCache->getRefFromObjectCache(path)", PATCH)

    def test_diagnostic_native_boundaries_remain_gated(self):
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_rpc3_stage_and_runner_are_identity_and_accounting_gated(self):
        self.assertIn("WP-1228-IMAGE-LOAD-PHASE-TIMING-DIAGNOSTIC", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1", RUN)
        self.assertIn("$_.requests -ne ($_.hits + $_.misses)", RUN)
        self.assertIn("$longboat[0].misses -eq 10", RUN)


if __name__ == "__main__":
    unittest.main()
