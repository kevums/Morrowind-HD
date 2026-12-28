import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1234-ps3-duplicate-uv-array-sharing.patch").read_text(encoding="utf-8")
TIMING = (ROOT / "overlays/openmw-0.51.0/wp1234-ps3-duplicate-uv-array-sharing-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-duplicate-uv-array-sharing-wp1234.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-duplicate-uv-array-sharing-nativepack-wp1234.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-duplicate-uv-array-sharing-rpcs3-wp1234.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-duplicate-uv-array-sharing-rpcs3-wp1234.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1234-duplicate-uv-array-sharing.json").read_text(encoding="utf-8"))


class DuplicateUvArraySharingTests(unittest.TestCase):
    def test_candidate_is_ps3_only_and_preserves_uv_set_fallback(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("std::vector<osg::ref_ptr<osg::Vec2Array>> ps3UvArrays", PATCH)
        self.assertIn("uvSet = 0", PATCH)
        self.assertIn("geometry->setTexCoordArray(textureStage, coordinates.get()", PATCH)

    def test_candidate_keeps_non_ps3_implementation(self):
        self.assertIn("#else", PATCH)
        self.assertIn("new osg::Vec2Array(static_cast<unsigned>(uvlist[uvSet].size())", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())
        self.assertNotIn("boundTextures.erase", PATCH)

    def test_probe_accounts_bindings_constructions_and_reuses(self):
        self.assertIn("mTexCoordBindings", TIMING)
        self.assertIn("mTexCoordArrays", TIMING)
        self.assertIn("uv_bindings=%u uv_arrays=%u uv_reuses=%u", TIMING)
        self.assertIn("mTexCoordBindings - ps3OsgTiming.mTexCoordArrays", TIMING)

    def test_build_temporarily_layers_and_reverses_candidate(self):
        self.assertIn("apply-openmw-duplicate-uv-array-sharing-wp1234.sh", BUILD)
        self.assertIn("apply-openmw-duplicate-uv-array-sharing-timing-wp1234.sh", BUILD)
        self.assertIn("wp1234_applied", BUILD)
        self.assertIn("wp1234_timing_applied", BUILD)
        self.assertIn("retired WP1233 probe", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("6ff188629ce02b2a47e567cf8918956aef6cb2fe4145789eaf1574f7877de7a8", PACKAGE)
        self.assertIn("280c98", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_stage_and_runner_are_diagnostic_only(self):
        self.assertIn("allocation_count_probe = $true", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("$reuses -gt 0", RUN)
        self.assertIn("$correctnessGate -and $reuseGate", RUN)

    def test_measured_candidate_is_rejected_for_zero_reuse(self):
        self.assertEqual(REPORT["decision"], "rejected")
        measured = REPORT["instrumented_candidate"]
        self.assertEqual(measured["uv_bindings"], 184)
        self.assertEqual(measured["uv_arrays_constructed"], 184)
        self.assertEqual(measured["uv_arrays_reused"], 0)
        self.assertFalse(REPORT["production_overlay_retained_in_active_source"])

    def test_rejection_does_not_claim_single_run_performance(self):
        self.assertIn("No performance credit", REPORT["single_run_timing_us"]["interpretation"])
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["hardware_package_created"])

    def test_hardware_record_correctly_names_first_cursor_package(self):
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
