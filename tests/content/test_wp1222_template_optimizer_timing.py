import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1222-ps3-template-optimizer-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-template-optimizer-timing-wp1222.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-template-optimizer-timing-nativepack-wp1222.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-template-optimizer-timing-rpcs3-wp1222.ps1").read_text(encoding="utf-8")


class TemplateOptimizerTimingTests(unittest.TestCase):
    def test_probe_is_ps3_only_and_bounded_by_wp1219(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("optimizer.setPs3TimingEnabled(ps3TraceColdLoad)", PATCH)
        self.assertIn("OPENMW_PS3_WP1222_TEMPLATE_OPTIMIZER_PHASE schema=1", PATCH)

    def test_all_current_template_optimizer_phases_are_measured(self):
        for field in ("total_us=", "flatten_us=", "share_us=", "redundant_us=", "merge_us=", "residual_us=", "flatten_passes="):
            self.assertIn(field, PATCH)

    def test_no_optimizer_option_or_render_policy_changes(self):
        self.assertIn("optimizer.optimize(loaded, options)", PATCH)
        self.assertNotIn("-                optimizer.optimize(loaded, options)", PATCH)
        self.assertNotIn("-                    = getOptimizationOptions()", PATCH)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)


if __name__ == "__main__":
    unittest.main()
