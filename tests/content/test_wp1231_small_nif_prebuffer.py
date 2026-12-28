import pathlib
import json
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1231-ps3-small-nif-prebuffer.patch").read_text(encoding="utf-8")
TIMING = (ROOT / "overlays/openmw-0.51.0/wp1231-ps3-small-nif-prebuffer-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-small-nif-prebuffer-wp1231.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-small-nif-prebuffer-nativepack-wp1231.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-small-nif-prebuffer-rpcs3-wp1231.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-small-nif-prebuffer-rpcs3-wp1231.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1231-small-nif-prebuffer.json").read_text(encoding="utf-8"))


class SmallNifPrebufferTests(unittest.TestCase):
    def test_candidate_is_ps3_only_and_bounded(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("256 * 1024", PATCH)
        self.assertIn("bytesLeft <= 0 || bytesLeft > sPs3NifPrebufferLimit", PATCH)

    def test_archive_stream_is_read_once_then_owned_by_memory_stream(self):
        self.assertIn("stream->read(bytes.data(), bytesLeft)", PATCH)
        self.assertIn("stream->gcount() != bytesLeft", PATCH)
        self.assertIn("std::make_unique<std::istringstream>", PATCH)
        self.assertLess(PATCH.index("prebufferSmallPs3Nif(mFilename, stream)"), PATCH.index("Files::getHash"))

    def test_hash_algorithm_and_visual_policy_are_unchanged(self):
        self.assertEqual(PATCH.count("Files::getHash"), 1)
        self.assertNotIn("MurmurHash3", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())
        self.assertNotIn("texture", PATCH.lower())

    def test_diagnostic_records_exact_prebuffer_size_without_extra_timed_printf(self):
        self.assertIn("mPrebufferedBytes", TIMING)
        self.assertIn("prebuffer_bytes=%u", TIMING)
        self.assertEqual(TIMING.count("std::printf"), 0)

    def test_build_uses_same_image_phase_route_and_excludes_retired_probes(self):
        self.assertIn("apply-openmw-image-load-phase-timing-wp1228.sh", BUILD)
        self.assertIn("apply-openmw-small-nif-prebuffer-timing-wp1231.sh", BUILD)
        self.assertIn("wp1231_timing_applied", BUILD)
        self.assertIn("git -C \"${source_root}\" apply --recount --unidiff-zero -R", BUILD)
        self.assertIn("prebuffer_bytes=%u", BUILD)
        self.assertIn("retired WP1229 probe", BUILD)

    def test_native_pack_is_pinned_to_wp1230_control_and_checks_abi(self):
        self.assertIn("8efd6d2171dddb625dddde5b8aaca7e0f43925a0e4b897bf2c0362ef48cbc16c", PACKAGE)
        self.assertIn("280c80", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_stage_reuses_known_good_route_without_creating_hardware_pkg(self):
        self.assertIn("wp1228-image-load-phase-timing-rpcs3-v1", STAGE)
        self.assertIn("small_nif_prebuffer_limit_bytes = 262144", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runtime_gate_requires_all_42_bounded_prebuffers_and_correctness(self):
        self.assertIn("$prebuffered.Count -eq 42", RUN)
        self.assertIn("$longboat[0].bytes -eq 204380", RUN)
        self.assertIn("$maxBytes -eq 204380", RUN)
        self.assertIn("$correctnessGate -and $prebufferGate -and $performanceGate", RUN)

    def test_runtime_compares_nif_work_against_wp1230_medians(self):
        self.assertIn("$controlMedianNifUs = [long]134238", RUN)
        self.assertIn("$controlMedianHashPlusBodyUs = [long]105021", RUN)
        self.assertIn("$candidateNifUs -lt $controlMedianNifUs", RUN)

    def test_promotion_uses_repeated_medians_and_preserves_quality(self):
        self.assertEqual(REPORT["decision"], "accepted")
        self.assertEqual(len(REPORT["candidate_runs"]), 3)
        self.assertTrue(all(run["correctness_passed"] for run in REPORT["candidate_runs"]))
        self.assertEqual(REPORT["median_reduction_percent"]["nif"], 14.35)
        self.assertEqual(REPORT["median_reduction_percent"]["resource_chain"], 9.98)
        self.assertFalse(REPORT["optimization"]["visual_policy_changed"])
        self.assertFalse(REPORT["hardware_package_created"])

    def test_hardware_record_names_wp1216_as_first_cursor_package(self):
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
