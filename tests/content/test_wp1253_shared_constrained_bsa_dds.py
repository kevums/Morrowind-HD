import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1253-shared-constrained-bsa-dds.json").read_text()
)
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1253-ps3-shared-constrained-bsa-dds.patch"
).read_text()
TIMING_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1253-ps3-shared-constrained-bsa-dds-timing.patch"
).read_text()
BUILDER = (ROOT / "scripts/build-openmw-shared-constrained-bsa-dds-wp1253.sh").read_text()
RUNNER = (ROOT / "scripts/run-shared-constrained-bsa-dds-rpcs3-wp1253.ps1").read_text()


class SharedConstrainedBsaDdsTests(unittest.TestCase):
    def test_candidate_is_ps3_only_bounded_and_quality_neutral(self):
        self.assertIn("#if defined(__PSL1GHT__)", PRODUCTION_PATCH)
        self.assertIn("sPs3SharedDdsLimit = 512 * 1024", PRODUCTION_PATCH)
        self.assertIn("isBoundedPs3Dds", PRODUCTION_PATCH)
        implementation = REPORT["implementation"]
        self.assertFalse(implementation["candidate_set_changed"])
        self.assertFalse(implementation["visual_policy_changed"])
        self.assertFalse(implementation["texture_format_changed"])
        self.assertFalse(implementation["distance_or_object_budget_changed"])
        self.assertFalse(implementation["non_ps3_behavior_changed"])

    def test_reader_is_reference_counted_and_serialized(self):
        self.assertIn("std::shared_ptr<Files::SharedFileReader>", PRODUCTION_PATCH)
        self.assertIn("std::mutex mMutex", PRODUCTION_PATCH)
        self.assertIn("std::lock_guard<std::mutex> lock(mMutex)", PRODUCTION_PATCH)
        self.assertIn("readAt(std::size_t position", PRODUCTION_PATCH)
        self.assertIn("if (mPosition != position)", PRODUCTION_PATCH)
        self.assertIn("File::seek(mFile, position)", PRODUCTION_PATCH)

    def test_streaming_path_does_not_prebuffer_full_dds(self):
        implementation = REPORT["implementation"]
        self.assertFalse(implementation["full_payload_prebuffer"])
        self.assertIn("8192-byte", implementation["stream_memory"])
        self.assertNotIn("std::istringstream", PRODUCTION_PATCH)
        self.assertNotIn("std::string bytes(file->mFileSize", PRODUCTION_PATCH)
        self.assertIn("mSharedFile->readAt", PRODUCTION_PATCH)

    def test_fallback_keeps_existing_constrained_stream(self):
        self.assertIn(
            "return Files::openConstrainedFileStream(mFilepath, file->mOffset, file->mFileSize);",
            PRODUCTION_PATCH,
        )
        self.assertIn("file.mFileSize > sPs3SharedDdsLimit", PRODUCTION_PATCH)

    def test_diagnostic_proves_lazy_shared_route(self):
        self.assertIn("OPENMW_PS3_WP1253_SHARED_BSA_ROUTE schema=1", TIMING_PATCH)
        self.assertIn("OPENMW_PS3_WP1253_SHARED_READER schema=1", TIMING_PATCH)
        self.assertIn("OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN", BUILDER)
        self.assertIn("$sums.open_count_sum -eq 0", RUNNER)
        self.assertIn("$sums.seek_count_sum -eq 0", RUNNER)
        self.assertIn("$readerOpens -ge 1", RUNNER)
        self.assertIn("$readerOpens -le 3", RUNNER)

    def test_all_runs_preserve_scene_save_stereo_and_memory(self):
        correctness = REPORT["correctness"]
        self.assertEqual(correctness["runs_passed"], 3)
        self.assertEqual(correctness["fatal_lines_total"], 0)
        self.assertEqual(correctness["distant_object_instances_per_run"], 108)
        self.assertTrue(correctness["ordinary_save_read_per_run"])
        self.assertTrue(correctness["compact_water_per_run"])
        self.assertTrue(correctness["stereo_fixed_ui_per_run"])
        self.assertGreaterEqual(
            correctness["minimum_available_bytes_floor"],
            correctness["required_memory_floor_bytes"],
        )

    def test_direct_image_io_slice_improves_in_all_runs(self):
        control = REPORT["control"]
        for run in REPORT["candidate_runs"]:
            self.assertLess(
                run["image_manager_microseconds"],
                control["image_manager_microseconds"],
            )
            self.assertLess(
                run["vfs_plus_decode_microseconds"],
                control["vfs_plus_decode_microseconds"],
            )
            self.assertEqual(run["file_open_calls_during_vfs"], 0)
            self.assertEqual(run["file_seek_calls_during_vfs"], 0)
            self.assertEqual(run["shared_reader_opens_at_marker"], 1)

    def test_acceptance_is_scoped_and_not_a_physical_claim(self):
        self.assertEqual(
            REPORT["decision"], "accepted_for_next_hardware_stable_baseline"
        )
        self.assertGreater(
            REPORT["median_change_percent"]["image_manager_reduction"], 20
        )
        self.assertGreater(
            REPORT["median_change_percent"]["vfs_plus_decode_reduction"], 20
        )
        self.assertGreater(
            REPORT["median_change_percent"]["resource_chain_increase"], 0
        )
        self.assertFalse(REPORT["production_overlay_applied"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertFalse(REPORT["physical_performance_claimed"])

    def test_hardware_gate_remains_wp1251(self):
        self.assertIn("WP1251 v2.28", REPORT["pending_hardware_gate"])
        self.assertIn("WP1248 failure transition", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
