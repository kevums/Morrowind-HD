import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1252-bounded-shared-bsa-dds.json").read_text()
)
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1252-ps3-bounded-shared-bsa-dds.patch"
).read_text()
TIMING_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1252-ps3-bounded-shared-bsa-dds-timing.patch"
).read_text()
BUILDER = (ROOT / "scripts/build-openmw-bounded-shared-bsa-dds-wp1252.sh").read_text()
RUNNER = (ROOT / "scripts/run-bounded-shared-bsa-dds-rpcs3-wp1252.ps1").read_text()


class BoundedSharedBsaDdsTests(unittest.TestCase):
    def test_candidate_is_ps3_only_bounded_and_dds_specific(self):
        self.assertIn("#if defined(__PSL1GHT__)", PRODUCTION_PATCH)
        self.assertIn("sPs3SharedDdsLimit = 512 * 1024", PRODUCTION_PATCH)
        self.assertIn("isBoundedPs3Dds", PRODUCTION_PATCH)
        self.assertIn("name[extension] == '.'", PRODUCTION_PATCH)
        self.assertIn("file.mFileSize > sPs3SharedDdsLimit", PRODUCTION_PATCH)

    def test_shared_handle_is_serialized_and_exact(self):
        self.assertIn("std::mutex mPs3DdsArchiveMutex", PRODUCTION_PATCH)
        self.assertIn("Platform::File::ScopedHandle mPs3DdsArchiveHandle", PRODUCTION_PATCH)
        self.assertIn("std::lock_guard<std::mutex>", PRODUCTION_PATCH)
        self.assertIn("Platform::File::seek", PRODUCTION_PATCH)
        self.assertIn("while (total < bytes.size())", PRODUCTION_PATCH)
        self.assertIn("if (read == 0)", PRODUCTION_PATCH)

    def test_existing_stream_is_the_explicit_fallback(self):
        self.assertIn(
            "return Files::openConstrainedFileStream(mFilepath, file->mOffset, file->mFileSize);",
            PRODUCTION_PATCH,
        )
        candidate = REPORT["candidate"]
        self.assertFalse(candidate["candidate_set_changed"])
        self.assertFalse(candidate["visual_policy_changed"])
        self.assertFalse(candidate["texture_format_changed"])
        self.assertFalse(candidate["distance_or_object_budget_changed"])
        self.assertFalse(candidate["non_ps3_behavior_changed"])

    def test_diagnostic_accounts_for_route_and_archive_calls(self):
        self.assertIn("OPENMW_PS3_WP1252_SHARED_BSA_DDS schema=1", TIMING_PATCH)
        self.assertIn("OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN", BUILDER)
        self.assertIn("$sums.open_count_sum -eq 0", RUNNER)
        self.assertIn("$sums.seek_count_sum -eq 42", RUNNER)
        self.assertIn("$candidateBytes -le ($candidateHits * $candidateLimit)", RUNNER)

    def test_mechanism_eliminated_repeated_archive_open(self):
        self.assertEqual(REPORT["control"]["file_open_calls"], 42)
        self.assertEqual(
            [run["file_open_calls"] for run in REPORT["candidate_runs"]],
            [0, 0, 0],
        )
        self.assertEqual(
            [run["file_seek_calls"] for run in REPORT["candidate_runs"]],
            [42, 42, 42],
        )
        self.assertEqual(
            REPORT["median_change_percent"]["file_open_call_reduction"], 100.0
        )

    def test_correctness_and_memory_floor_survived_all_runs(self):
        correctness = REPORT["correctness"]
        self.assertEqual(correctness["runs_preserving_correctness"], 3)
        self.assertEqual(correctness["fatal_lines_total"], 0)
        self.assertEqual(correctness["distant_object_instances_per_run"], 108)
        self.assertTrue(correctness["ordinary_save_read_per_run"])
        self.assertTrue(correctness["compact_water_per_run"])
        self.assertTrue(correctness["stereo_fixed_ui_per_run"])
        self.assertGreaterEqual(
            correctness["minimum_available_bytes_floor"],
            correctness["required_memory_floor_bytes"],
        )

    def test_rejection_uses_whole_chain_and_memory_constraints(self):
        self.assertEqual(REPORT["decision"], "rejected_full_payload_prebuffer_design")
        self.assertGreater(
            REPORT["median_change_percent"]["image_manager_reduction"], 0
        )
        self.assertGreater(
            REPORT["median_change_percent"]["resource_chain_increase"], 0
        )
        self.assertFalse(REPORT["production_overlay_applied"])
        self.assertFalse(REPORT["hardware_package_created"])

    def test_next_candidate_keeps_descriptor_reuse_without_full_payload_copy(self):
        next_candidate = REPORT["next_candidate"]
        self.assertIn("shared archive reader", next_candidate)
        self.assertIn("constrained stream buffer", next_candidate)
        self.assertIn("does not allocate or copy the complete DDS entry", next_candidate)

    def test_hardware_gate_tracks_wp1248_failure_and_wp1251_isolation(self):
        gate = REPORT["pending_hardware_gate"]
        self.assertIn("WP1248", gate)
        self.assertIn("black-screen console freeze", gate)
        self.assertIn("WP1251 v2.28", gate)


if __name__ == "__main__":
    unittest.main()
