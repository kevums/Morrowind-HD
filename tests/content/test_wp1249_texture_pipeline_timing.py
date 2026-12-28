import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1249-ps3-texture-pipeline-timing.patch").read_text()
BUILD = (ROOT / "scripts/build-openmw-texture-pipeline-timing-wp1249.sh").read_text()
PACKAGE = (
    ROOT / "scripts/package-openmw-texture-pipeline-timing-nativepack-wp1249.sh"
).read_text()
STAGE = (ROOT / "scripts/stage-texture-pipeline-timing-rpcs3-wp1249.ps1").read_text()
RUN = (ROOT / "scripts/run-texture-pipeline-timing-rpcs3-wp1249.ps1").read_text()
REPORT = json.loads((ROOT / "reports/renderer/wp1249-texture-pipeline-timing.json").read_text())


class TexturePipelineTimingTests(unittest.TestCase):
    def test_probe_splits_post_semantic_cache_texture_work(self):
        for member in (
            "mTexturePropertyUs",
            "mTextureLoopUs",
            "mTextureAttachUs",
            "mTextureObjectUs",
            "mTextureBindUs",
            "mTextureSemanticLookupUs",
            "mTextureSemanticBindUs",
            "mTextureBookkeepingUs",
            "mTextureClearUs",
            "mTextureControllersUs",
        ):
            self.assertIn(member, PATCH)
        self.assertIn("OPENMW_PS3_WP1249_TEXTURE_PIPELINE schema=1", PATCH)

    def test_probe_counts_full_texture_population(self):
        for counter in (
            "mTexturePropertyCount",
            "mTextureLoopIterationCount",
            "mTextureActiveStageCount",
            "mTextureAttachCount",
            "mTextureSemanticLookupCount",
            "mTextureEmptySourceSkipCount",
            "mTextureUnhandledStageCount",
        ):
            self.assertIn(counter, PATCH)
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$sums.property_count_sum -eq 184", RUN)
        self.assertIn("$sums.attach_count_sum -eq 184", RUN)

    def test_build_layers_control_timing_and_restores_it(self):
        for marker in ("wp1228_applied", "wp1231_timing_applied", "wp1249_applied"):
            self.assertIn(marker, BUILD)
        self.assertIn("OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE", BUILD)
        self.assertIn("git -C \"${source_root}\" apply --recount --unidiff-zero -R", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("1e5768e7533f1cbd597b41ab712e8180cebf5ff19325db5dc9b0925a208261f8", PACKAGE)
        self.assertIn("280cf8", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_stage_and_runner_pin_signed_diagnostic(self):
        expected = "d5bf5cbab362c86d2a812fc4f03b73b5d9d7915594c756b8b207a131f997d837"
        self.assertIn(expected, STAGE)
        self.assertIn(expected, RUN)

    def test_report_accounts_texture_and_image_bottleneck(self):
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(REPORT["texture_population"]["attachments"], 184)
        self.assertEqual(REPORT["texture_pipeline_microseconds"]["image_manager"], 59690)
        self.assertEqual(REPORT["image_manager_microseconds"]["vfs_open_plus_decode"], 52197)
        self.assertAlmostEqual(REPORT["semantic_cache_validation"]["reduction_percent"], 80.46)

    def test_report_preserves_correctness_and_evidence_boundaries(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["production_baseline_changed"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("do not establish physical-PS3 frame time", REPORT["measurement_boundary"])
        self.assertIn("WP1248 v2.27", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
