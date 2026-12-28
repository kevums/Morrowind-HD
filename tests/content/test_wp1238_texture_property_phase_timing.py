import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1238-ps3-texture-property-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-texture-property-phase-timing-wp1238.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-texture-property-phase-timing-nativepack-wp1238.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-texture-property-phase-timing-rpcs3-wp1238.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-texture-property-phase-timing-rpcs3-wp1238.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1238-texture-property-phase-timing.json").read_text(encoding="utf-8"))


class TexturePropertyPhaseTimingTests(unittest.TestCase):
    def test_probe_splits_each_action_without_changing_visual_state(self):
        for marker in (
            "mTextureObjectUs",
            "mTextureBindUs",
            "mTextureTypeUs",
            "mTextureTypeBindUs",
            "mTextureBookkeepingUs",
            "mTextureClearUs",
            "mTextureControllersUs",
        ):
            self.assertIn(marker, PATCH)
        self.assertNotIn("setWrap(osg::Texture::WRAP_S, true", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())

    def test_probe_counts_full_texture_population(self):
        self.assertIn("mTextureAttachCount", PATCH)
        self.assertIn("mTextureTypeCount", PATCH)
        self.assertIn("mTexturePropertyCount", PATCH)
        self.assertIn("$sums.property_count_sum -eq 184", RUN)
        self.assertIn("$sums.attach_count_sum -eq 184", RUN)
        self.assertIn("$sums.type_count_sum -eq 184", RUN)

    def test_build_layers_required_probes_and_excludes_retired_ones(self):
        for marker in ("wp1228_applied", "wp1232_applied", "wp1237_applied", "wp1238_applied"):
            self.assertIn(marker, BUILD)
        self.assertIn("geometry_primitive_us=%llu", BUILD)
        self.assertIn("array_seen=%u/%u/%u/%u", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("2020cd74e131594e530429e50dab03a9ed8fc9840628a6483f1d2e3a27f3733b", PACKAGE)
        self.assertIn("280cb0", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_stage_and_runner_pin_signed_image(self):
        expected = "67cfb7ea6bc9e1cbc1f2d45d81844940db19c8d13ae0d340fba4367feb11ba72"
        self.assertIn(expected, STAGE)
        self.assertIn(expected, RUN)

    def test_report_selects_quality_neutral_semantic_cache(self):
        self.assertEqual(REPORT["decision"], "implement_ps3_semantic_texture_type_cache")
        self.assertEqual(REPORT["population"]["texture_attachments"], 184)
        timing = REPORT["aggregate_microseconds"]
        self.assertEqual(timing["texture_type_allocation_and_sharing"], 2681)
        self.assertEqual(timing["texturing_excluding_image_and_path"], 17750)

    def test_report_preserves_measurement_and_hardware_boundaries(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("not physical-PS3 frame-time claims", REPORT["measurement_boundary"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
