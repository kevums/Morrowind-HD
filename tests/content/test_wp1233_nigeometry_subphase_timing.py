import pathlib
import json
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1233-ps3-nigeometry-subphase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-nigeometry-subphase-timing-wp1233.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-nigeometry-subphase-timing-nativepack-wp1233.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-nigeometry-subphase-timing-rpcs3-wp1233.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-nigeometry-subphase-timing-rpcs3-wp1233.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1233-nigeometry-subphase-timing.json").read_text(encoding="utf-8"))


class NiGeometrySubphaseTimingTests(unittest.TestCase):
    def test_geometry_is_split_at_quality_neutral_boundaries(self):
        self.assertIn("mGeometryPrimitiveUs", PATCH)
        self.assertIn("mGeometryArrayUs", PATCH)
        self.assertIn("mGeometryDrawablePropertyUs", PATCH)
        self.assertIn("Ps3OsgPhaseTimer", PATCH)

    def test_morrowind_and_bethesda_geometry_are_counted_separately(self):
        self.assertIn("mNiGeometryCount", PATCH)
        self.assertIn("mBsGeometryCount", PATCH)

    def test_diagnostic_does_not_change_scene_output(self):
        self.assertNotIn("setVertexArray(nullptr", PATCH)
        self.assertNotIn("setTexCoordArray(nullptr", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())
        self.assertIn("geometry_primitive_us=%llu", PATCH)

    def test_build_stacks_all_required_probes_and_restores_them(self):
        self.assertIn("apply-openmw-image-load-phase-timing-wp1228.sh", BUILD)
        self.assertIn("apply-openmw-osg-conversion-phase-timing-wp1232.sh", BUILD)
        self.assertIn("apply-openmw-nigeometry-subphase-timing-wp1233.sh", BUILD)
        self.assertIn("wp1233_applied", BUILD)
        self.assertIn("OPENMW_PS3_WP1183", BUILD)

    def test_native_pack_is_pinned_to_wp1232_and_checks_abi(self):
        self.assertIn("57a69f58089172ccae6f224646f4f39a7ce1ba9393d3c80b94ac00cbbb95dc87", PACKAGE)
        self.assertIn("6b4d23d3837f769d8faf9646680a0f3a1493fcba6537f99fc80b349b30869203", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)

    def test_stage_is_diagnostic_and_preserves_hardware_boundary(self):
        self.assertIn("WP-1233-NIGEOMETRY-SUBPHASE-TIMING-DIAGNOSTIC", STAGE)
        self.assertIn("source_work_package = 'WP-1232-OSG-CONVERSION-PHASE-TIMING'", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runtime_requires_complete_morrowind_geometry_accounting(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$sums.geometries_sum -eq 184", RUN)
        self.assertIn("$sums.ni_geometries_sum -eq 184", RUN)
        self.assertIn("$sums.bs_geometries_sum -eq 0", RUN)
        self.assertIn("$accountingGate", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)

    def test_report_selects_duplicate_uv_array_candidate(self):
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(REPORT["geometry_corpus"]["morrowind_nigeometry"], 184)
        self.assertEqual(REPORT["geometry_share_percent"]["vertex_normal_color_uv_arrays"], 51.30)
        self.assertIn("duplicate UV-array sharing", REPORT["next_candidate"]["name"])
        self.assertTrue(REPORT["gates"]["correctness_passed"])
        self.assertFalse(REPORT["timing_overlays_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
