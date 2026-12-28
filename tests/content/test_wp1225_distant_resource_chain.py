import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1225-ps3-distant-resource-chain-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-distant-resource-chain-wp1225.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-distant-resource-chain-nativepack-wp1225.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-distant-resource-chain-rpcs3-wp1225.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-distant-resource-chain-rpcs3-wp1225.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1225-distant-resource-chain-timing.json").read_text(encoding="utf-8"))


class DistantResourceChainTests(unittest.TestCase):
    def test_probe_is_ps3_only_and_bounded(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("ps3DistantSample != 0 ? &ps3NifTiming : nullptr", PATCH)
        self.assertIn("OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1", PATCH)

    def test_path_parse_image_and_graph_phases_are_identified(self):
        for field in (
            "path_fnv1a64=", "nif_cache_lookup_us=", "nif_vfs_open_us=", "nif_hash_us=",
            "nif_parse_body_us=", "nif_cache_insert_us=", "records=", "image_requests=",
            "image_hits=", "image_misses=", "image_us=", "osg_graph_us=",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("Files::getHash", PATCH)
        self.assertIn("bool* cacheHit = nullptr", PATCH)

    def test_diagnostic_preserves_policy_and_owner_boundary(self):
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)
        self.assertNotIn("meshes/x/ex_longboat02.nif", PATCH)

    def test_runner_requires_exact_bounded_chain_and_accounting(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$expectedLongboatHash = 'd7454375ef9ea723'", RUN)
        self.assertIn("$dominant[0].path -eq $expectedLongboatHash", RUN)
        self.assertIn("$_.image_requests -ne ($_.image_hits + $_.image_misses)", RUN)

    def test_runtime_attribution_is_recorded_without_cross_run_claim(self):
        self.assertEqual(REPORT["status"], "diagnostic_complete")
        self.assertFalse(REPORT["comparison_contract"]["cross_run_speed_claim"])
        self.assertEqual(REPORT["cold_load_samples"], 42)
        self.assertEqual(REPORT["dominant_model"]["path_fnv1a64"], "d7454375ef9ea723")
        self.assertEqual(REPORT["dominant_model"]["records"], 236)
        self.assertEqual(REPORT["dominant_model"]["image_requests"], 43)
        self.assertEqual(REPORT["dominant_model"]["image_misses"], 10)
        self.assertTrue(REPORT["passed_correctness"])


if __name__ == "__main__":
    unittest.main()
