import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1235-ps3-nigeometry-array-subphase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-nigeometry-array-subphase-timing-wp1235.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-nigeometry-array-subphase-timing-nativepack-wp1235.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-nigeometry-array-subphase-timing-rpcs3-wp1235.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-nigeometry-array-subphase-timing-rpcs3-wp1235.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1235-nigeometry-array-subphase-timing.json").read_text(encoding="utf-8"))


class NiGeometryArraySubphaseTimingTests(unittest.TestCase):
    def test_probe_times_every_array_semantic(self):
        for marker in (
            "mGeometryVertexArrayUs",
            "mGeometryNormalArrayUs",
            "mGeometryColorArrayUs",
            "mGeometryUvArrayUs",
        ):
            self.assertIn(marker, PATCH)

    def test_probe_counts_arrays_and_elements(self):
        for marker in (
            "mVertexArrayCount",
            "mNormalArrayCount",
            "mColorArrayCount",
            "mUvArrayCount",
            "mVertexElementCount",
            "mNormalElementCount",
            "mColorElementCount",
            "mUvElementCount",
        ):
            self.assertIn(marker, PATCH)

    def test_probe_does_not_change_geometry_values_or_selection(self):
        self.assertIn("vertices.data()", PATCH)
        self.assertIn("normals.data()", PATCH)
        self.assertIn("colors.data()", PATCH)
        self.assertIn("uvlist[uvSet].data()", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())
        self.assertNotIn("boundTextures.erase", PATCH)

    def test_build_layers_and_reverses_all_diagnostics(self):
        for name in ("wp1228_applied", "wp1232_applied", "wp1233_applied", "wp1235_applied"):
            self.assertIn(name, BUILD)
        self.assertIn("rejected WP1234 candidate", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("7fbe72c3c02f8b6efc9241c4b9b7183c97ddb6c3d0b5887e1e0df72b2f546d98", PACKAGE)
        self.assertIn("280cb0", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_runtime_requires_complete_accounted_corpus(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$sums.vertex_arrays_sum -eq 184", RUN)
        self.assertIn("$sums.uv_arrays_sum -eq 184", RUN)
        self.assertIn("$correctnessGate -and $timingGate", RUN)

    def test_report_identifies_uv_as_largest_measured_semantic(self):
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(REPORT["aggregate"]["uv_us"], 5594)
        self.assertGreater(REPORT["aggregate"]["uv_us"], REPORT["aggregate"]["normal_us"])
        self.assertEqual(REPORT["aggregate"]["source_bytes_copied"], 529584)
        self.assertTrue(REPORT["correctness"]["passed"])

    def test_measurement_is_not_promoted_to_production(self):
        self.assertFalse(REPORT["timing_overlays_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("Nested diagnostic timers", REPORT["measurement_boundary"])

    def test_hardware_record_correctly_names_first_cursor_package(self):
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
