import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1227-ps3-nif-factory-lookup-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-nif-factory-lookup-timing-wp1227.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-nif-factory-lookup-timing-nativepack-wp1227.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-nif-factory-lookup-timing-rpcs3-wp1227.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-nif-factory-lookup-timing-rpcs3-wp1227.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1227-nif-factory-lookup-timing.json").read_text(encoding="utf-8"))


class NifFactoryLookupTimingTests(unittest.TestCase):
    def test_probe_is_ps3_only_and_uses_existing_bounded_sample(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("OPENMW_PS3_WP1227_NIF_FACTORY_LOOKUP schema=1", PATCH)
        self.assertIn("ps3DistantSample", PATCH)

    def test_factory_lookup_is_split_from_parse_body(self):
        self.assertIn("factories.find(rec)", PATCH)
        for field in ("lookups=%u", "lookup_us=%llu", "parse_body_us=%llu", "non_factory_us=%llu"):
            self.assertIn(field, PATCH)

    def test_diagnostic_native_boundaries_remain_gated(self):
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)

    def test_runner_requires_complete_accounting_and_longboat_identity(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$_.parse_body_us -ne ($_.lookup_us + $_.non_factory_us)", RUN)
        self.assertIn("$longboat[0].lookups -eq 236", RUN)

    def test_factory_candidate_is_deferred_and_source_reverted(self):
        self.assertEqual(REPORT["status"], "diagnostic_complete")
        self.assertFalse(REPORT["production_candidate_warranted"])
        self.assertTrue(REPORT["source_overlay_reverted"])
        self.assertEqual(REPORT["factory"]["lookups"], 980)
        self.assertEqual(REPORT["factory"]["lookup_share_percent"], 6.53)
        self.assertTrue(REPORT["passed_correctness"])


if __name__ == "__main__":
    unittest.main()
