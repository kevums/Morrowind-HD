import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1224-ps3-distant-nif-load-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-distant-nif-load-timing-wp1224.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-distant-nif-load-timing-nativepack-wp1224.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-distant-nif-load-timing-rpcs3-wp1224.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1224-distant-nif-load-phase-timing.json").read_text(encoding="utf-8"))


class DistantNifLoadTimingTests(unittest.TestCase):
    def test_probe_is_ps3_only_and_bounded_by_wp1219(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("ps3TraceColdLoad ? ps3ColdIndex + 1 : 0", PATCH)
        self.assertIn("OPENMW_PS3_WP1224_DISTANT_NIF_LOAD_PHASE schema=1", PATCH)

    def test_nif_get_and_osg_conversion_are_split(self):
        for field in ("total_us=", "nif_get_us=", "osg_convert_us=", "nif_cache_hit=", "roots=", "skinning="):
            self.assertIn(field, PATCH)
        self.assertIn("bool* cacheHit = nullptr", PATCH)
        self.assertIn("ps3DistantSample != 0 ? &ps3NifCacheHit : nullptr", PATCH)

    def test_diagnostic_changes_no_policy(self):
        self.assertNotIn("-            return NifOsg::Loader::load", PATCH)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)

    def test_runtime_measurement_is_recorded(self):
        self.assertEqual(REPORT["status"], "diagnostic_complete")
        self.assertEqual(REPORT["cold_load_samples"], 42)
        self.assertEqual(REPORT["nif_cache"]["misses"], 42)
        self.assertEqual(REPORT["nif_cache"]["hits"], 0)
        self.assertEqual(REPORT["aggregate_us"]["nif_get"], 193594)
        self.assertEqual(REPORT["aggregate_us"]["osg_convert"], 190898)
        self.assertEqual(REPORT["coverage"]["distant_instances"], 108)
        self.assertEqual(REPORT["coverage"]["fatal_lines"], 0)


if __name__ == "__main__":
    unittest.main()
