import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1237-ps3-node-property-kind-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-node-property-kind-timing-wp1237.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-node-property-kind-timing-nativepack-wp1237.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-node-property-kind-timing-rpcs3-wp1237.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-node-property-kind-timing-rpcs3-wp1237.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1237-node-property-kind-timing.json").read_text(encoding="utf-8"))


class NodePropertyKindTimingTests(unittest.TestCase):
    def test_probe_is_context_anchored_before_dispatch(self):
        function_context = "void handleProperty(const Nif::NiProperty* property"
        self.assertIn(function_context, PATCH)
        dispatch = PATCH.index("\n             switch (property->mRecordType)")
        self.assertLess(PATCH.index("Ps3OsgPhaseTimer ps3PropertyKindTimer"), dispatch)

    def test_categories_are_non_overlapping_and_complete(self):
        for marker in (
            "mPropertyTexturingCount",
            "mPropertyNoopCount",
            "mPropertyDepthCount",
            "mPropertyStencilCount",
            "mPropertyWireframeCount",
            "mPropertyFogCount",
            "mPropertyBethesdaCount",
            "mPropertyOtherCount",
        ):
            self.assertIn(marker, PATCH)
        self.assertIn("$categoryCount -ne $_.properties", RUN)
        self.assertIn("$sums.properties_sum -eq 438", RUN)

    def test_build_layers_only_required_timing_probes(self):
        self.assertIn("wp1228_applied", BUILD)
        self.assertIn("wp1232_applied", BUILD)
        self.assertIn("wp1237_applied", BUILD)
        self.assertIn("geometry_primitive_us=%llu", BUILD)
        self.assertIn("array_seen=%u/%u/%u/%u", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("ee3d231a166a3fffc747ab43032fc8ea4e4b74789b6e715a0057e4431d9cdf99", PACKAGE)
        self.assertIn("280cb0", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_stage_and_runner_pin_corrected_v2_image(self):
        expected = "74e486dc4e8471a19d809fe9eaeea70ca6ffadf95abca8ff647b6d7c3bec0e74"
        self.assertIn(expected, STAGE)
        self.assertIn(expected, RUN)
        self.assertIn("nativepack-v2", STAGE)
        self.assertIn("rpcs3-v2", RUN)

    def test_report_accounts_for_every_property(self):
        population = REPORT["dispatch_population"]
        self.assertEqual(population["properties"], 438)
        self.assertEqual(population["texturing"] + population["noop"] + population["depth"], 438)
        self.assertTrue(population["accounting_passed"])

    def test_report_targets_non_image_texture_setup(self):
        self.assertEqual(REPORT["decision"], "target_texture_property_state_setup")
        timing = REPORT["aggregate_microseconds"]
        self.assertEqual(timing["texturing_excluding_image"], 24021)
        self.assertEqual(timing["noop"] + timing["depth"], 1308)
        self.assertGreater(timing["texturing_excluding_image_share_of_property_excluding_image_percent"], 89)

    def test_report_preserves_measurement_and_hardware_boundaries(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("not physical-PS3 frame-time claims", REPORT["measurement_boundary"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
