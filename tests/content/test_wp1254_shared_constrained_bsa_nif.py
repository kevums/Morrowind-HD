import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1254-shared-constrained-bsa-nif.json").read_text()
)
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1254-ps3-shared-constrained-bsa-nif.patch"
).read_text()
BASE_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1253-ps3-shared-constrained-bsa-dds.patch"
).read_text()
TIMING_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1254-ps3-shared-constrained-bsa-nif-timing.patch"
).read_text()
BUILDER = (ROOT / "scripts/build-openmw-shared-constrained-bsa-nif-wp1254.sh").read_text()
RUNNER = (ROOT / "scripts/run-shared-constrained-bsa-nif-rpcs3-wp1254.ps1").read_text()


class SharedConstrainedBsaNifTests(unittest.TestCase):
    def test_candidate_is_ps3_only_and_bounded(self):
        self.assertIn("#if defined(__PSL1GHT__)", PRODUCTION_PATCH)
        self.assertIn("sPs3SharedNifLimit = 256 * 1024", PRODUCTION_PATCH)
        self.assertIn("isBoundedPs3Nif", PRODUCTION_PATCH)
        self.assertIn("name[extension + 1]) == 'n'", PRODUCTION_PATCH)
        self.assertIn("file.mFileSize > sPs3SharedNifLimit", PRODUCTION_PATCH)

    def test_candidate_reuses_wp1253_reader(self):
        self.assertIn("mPs3SharedArchiveReader", PRODUCTION_PATCH)
        self.assertIn(
            "openConstrainedFileStream(mPs3SharedArchiveReader", PRODUCTION_PATCH
        )
        self.assertIn(
            "apply-openmw-shared-constrained-bsa-dds-wp1253.sh", BUILDER
        )
        self.assertNotIn("std::istringstream", PRODUCTION_PATCH)
        self.assertNotIn("std::string bytes", PRODUCTION_PATCH)

    def test_fallback_and_existing_nif_policy_are_preserved(self):
        self.assertIn(
            "return Files::openConstrainedFileStream(mFilepath, file->mOffset, file->mFileSize);",
            BASE_PATCH,
        )
        implementation = REPORT["implementation"]
        self.assertFalse(implementation["nif_parser_changed"])
        self.assertFalse(implementation["hash_algorithm_changed"])
        self.assertFalse(implementation["nif_prebuffer_limit_changed"])
        self.assertFalse(implementation["candidate_set_changed"])
        self.assertFalse(implementation["visual_policy_changed"])
        self.assertFalse(implementation["non_ps3_behavior_changed"])

    def test_diagnostic_marks_both_routes_and_one_reader(self):
        self.assertIn("OPENMW_PS3_WP1254_SHARED_BSA_DDS_ROUTE", TIMING_PATCH)
        self.assertIn("OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE", TIMING_PATCH)
        self.assertIn("OPENMW_PS3_WP1254_SHARED_READER", TIMING_PATCH)
        for run in REPORT["candidate_runs"]:
            self.assertEqual(run["dds_route_checkpoint_hits"], 42)
            self.assertEqual(run["nif_route_checkpoint_hits"], 42)
            self.assertEqual(run["shared_reader_checkpoint_calls"], 84)
            self.assertEqual(run["shared_reader_checkpoint_opens"], 1)

    def test_checkpoint_byte_domains_are_not_equated(self):
        interpretation = REPORT["checkpoint_interpretation"]
        self.assertTrue(interpretation["byte_domains_not_equated"])
        self.assertIn("global first-42", interpretation["route_counters"])
        self.assertIn("first-84-call", interpretation["reader_counter"])
        self.assertNotIn("$nifBytes -eq 736620", RUNNER)
        self.assertIn("$prebufferBytes -eq 736620", RUNNER)

    def test_all_runs_preserve_workload_and_renderer_correctness(self):
        correctness = REPORT["correctness"]
        self.assertEqual(correctness["runs_passed"], 3)
        self.assertEqual(correctness["fatal_lines_total"], 0)
        self.assertEqual(correctness["distant_object_instances_per_run"], 108)
        self.assertTrue(correctness["ordinary_save_read_per_run"])
        self.assertTrue(correctness["compact_water_per_run"])
        self.assertTrue(correctness["stereo_fixed_ui_per_run"])
        self.assertEqual(correctness["nif_prebuffer_markers_per_run"], 42)
        self.assertEqual(correctness["nif_prebuffer_bytes_per_run"], 736620)
        self.assertGreaterEqual(
            correctness["minimum_available_bytes_floor"],
            correctness["required_memory_floor_bytes"],
        )

    def test_direct_nif_vfs_slice_improves_in_every_run(self):
        slowest_candidate = max(
            run["nif_vfs_open_microseconds"] for run in REPORT["candidate_runs"]
        )
        fastest_control = min(
            run["nif_vfs_open_microseconds"] for run in REPORT["control_runs"]
        )
        self.assertLess(slowest_candidate, fastest_control)
        self.assertGreater(
            REPORT["median_change_percent"]["nif_vfs_open_reduction"], 90
        )

    def test_nif_and_complete_chain_improve_in_every_run(self):
        self.assertLess(
            max(run["nif_microseconds"] for run in REPORT["candidate_runs"]),
            min(run["nif_microseconds"] for run in REPORT["control_runs"]),
        )
        self.assertLess(
            max(
                run["resource_chain_microseconds"]
                for run in REPORT["candidate_runs"]
            ),
            min(
                run["resource_chain_microseconds"] for run in REPORT["control_runs"]
            ),
        )

    def test_acceptance_is_queued_and_not_a_hardware_claim(self):
        self.assertEqual(
            REPORT["decision"], "accepted_for_next_hardware_stable_baseline"
        )
        self.assertFalse(REPORT["production_overlay_applied"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertFalse(REPORT["physical_performance_claimed"])
        self.assertIn("WP1251 v2.28", REPORT["pending_hardware_gate"])
        self.assertIn("WP1248 failure transition", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
