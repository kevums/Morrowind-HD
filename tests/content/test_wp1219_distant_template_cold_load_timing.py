import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1219-ps3-distant-template-cold-load-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-distant-template-cold-load-timing-wp1219.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-distant-template-cold-load-timing-nativepack-wp1219.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-distant-template-cold-load-timing-rpcs3-wp1219.ps1").read_text(encoding="utf-8")


class DistantTemplateColdLoadTimingTests(unittest.TestCase):
    def test_optional_api_flag_is_backward_compatible(self):
        self.assertIn("bool ps3DistantTrace = false", PATCH)
        self.assertIn("getTemplate(model, false, !activeGrid)", PATCH)

    def test_trace_is_ps3_only_and_bounded(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("ps3ColdIndex < 64", PATCH)
        self.assertIn("OPENMW_PS3_WP1219_DISTANT_TEMPLATE_COLD_LOAD schema=1", PATCH)

    def test_trace_separates_cold_load_stages(self):
        for field in ("total_us=", "load_us=", "filters_us=", "shader_us=", "optimize_us=", "bound_us=", "cache_insert_us="):
            self.assertIn(field, PATCH)

    def test_no_render_policy_change(self):
        self.assertIn("const bool optimizeTemplate = canOptimize(path.value())", PATCH)
        self.assertIn("loaded->accept(*shaderVisitor)", PATCH)
        self.assertNotIn("-                optimizer.optimize(loaded, options)", PATCH)
        self.assertNotIn("-            loaded->accept(*shaderVisitor)", PATCH)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)


if __name__ == "__main__":
    unittest.main()
