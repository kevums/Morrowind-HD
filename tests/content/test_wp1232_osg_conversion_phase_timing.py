import pathlib
import json
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1232-ps3-osg-conversion-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-osg-conversion-phase-timing-wp1232.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-osg-conversion-phase-timing-nativepack-wp1232.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-osg-conversion-phase-timing-rpcs3-wp1232.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-osg-conversion-phase-timing-rpcs3-wp1232.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1232-osg-conversion-phase-timing.json").read_text(encoding="utf-8"))


class OsgConversionPhaseTimingTests(unittest.TestCase):
    def test_phase_timers_are_diagnostic_only_and_non_overlapping(self):
        for field in (
            "mPropertyUs", "mGeometryUs", "mControllerUs", "mParticleUs",
            "mExtraUs", "mEffectUs", "mFinalizeUs",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("Ps3OsgPhaseTimer", PATCH)
        self.assertNotIn("mChildrenUs", PATCH)

    def test_counts_cover_nodes_geometry_and_property_dispatch(self):
        self.assertIn("mNodeCount", PATCH)
        self.assertIn("mGeometryCount", PATCH)
        self.assertIn("mPropertyCount", PATCH)

    def test_marker_extends_existing_resource_chain_without_visual_changes(self):
        self.assertIn("loader_us=%llu property_us=%llu", PATCH)
        self.assertIn("geometry_us=%llu controller_us=%llu", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())
        self.assertNotIn("setNodeMask(0", PATCH)

    def test_build_stacks_on_wp1231_and_removes_temporary_probes(self):
        self.assertIn("prebufferSmallPs3Nif", BUILD)
        self.assertIn("apply-openmw-image-load-phase-timing-wp1228.sh", BUILD)
        self.assertIn("apply-openmw-osg-conversion-phase-timing-wp1232.sh", BUILD)
        self.assertIn("wp1232_applied", BUILD)
        self.assertIn("OPENMW_PS3_WP1183", BUILD)

    def test_native_pack_is_pinned_and_checks_abi(self):
        self.assertIn("6b4d23d3837f769d8faf9646680a0f3a1493fcba6537f99fc80b349b30869203", PACKAGE)
        self.assertIn("b58fb8a195169eb79b697d5ca1d630c3bc4590dc1c4f4fd434b52c0233d7a7e0", PACKAGE)
        self.assertIn("280cb0", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)

    def test_stage_is_diagnostic_and_not_a_hardware_package(self):
        self.assertIn("WP-1232-OSG-CONVERSION-PHASE-TIMING-DIAGNOSTIC", STAGE)
        self.assertIn("source_work_package = 'WP-1231-SMALL-NIF-PREBUFFER'", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runtime_requires_complete_accounted_correct_scene(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$samples.Count -eq 42", RUN)
        self.assertIn("$accountingGate", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("$correctnessGate -and $timingGate", RUN)

    def test_runtime_subtracts_nested_image_time_from_property_phase(self):
        self.assertIn("property_non_image_us", RUN)
        self.assertIn("$propertyUs - $imageUs", RUN)
        self.assertIn("dominant_graph_phase", RUN)

    def test_report_targets_geometry_from_correct_accounted_evidence(self):
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(REPORT["samples"], 42)
        self.assertEqual(REPORT["graph_share_percent"]["geometry"], 41.43)
        self.assertEqual(REPORT["dominant_model"]["geometry_us"], 5855)
        self.assertTrue(REPORT["gates"]["correctness_passed"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
