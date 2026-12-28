import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1220-ps3-shader-visitor-phase-timing.patch").read_text(encoding="utf-8")
APPLY = (ROOT / "scripts/apply-openmw-shader-visitor-timing-wp1220.sh").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-shader-visitor-timing-wp1220.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-shader-visitor-timing-nativepack-wp1220.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-shader-visitor-timing-rpcs3-wp1220.ps1").read_text(encoding="utf-8")


class ShaderVisitorTimingTests(unittest.TestCase):
    def test_probe_is_ps3_only_and_reuses_wp1219_bound(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("setPs3TimingEnabled(ps3TraceColdLoad)", PATCH)
        self.assertIn("OPENMW_PS3_WP1220_SHADER_VISITOR_PHASE schema=1", PATCH)

    def test_nested_phases_and_counts_are_exposed(self):
        for field in (
            "visitor_us=", "state_us=", "create_us=", "program_us=", "adjust_us=", "residual_us=",
            "nodes=", "drawables=", "geometries=", "statesets=", "programs=", "unique_programs=", "adjusts=",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("++mPs3Timing.stateSetCalls", PATCH)
        self.assertIn("mPs3Timing.uniquePrograms", PATCH)

    def test_no_shader_or_render_policy_is_changed(self):
        self.assertIn("auto program = mShaderManager.getProgram(shaderPrefix, defineMap, mProgramTemplate)", PATCH)
        self.assertIn("loaded->accept(*shaderVisitor)", PATCH)
        self.assertNotIn("-        auto program = mShaderManager.getProgram", PATCH)
        self.assertNotIn("-            loaded->accept(*shaderVisitor)", PATCH)
        self.assertIn("git -C \"${source_root}\" apply --recount", APPLY)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("visual_policy_changed = $false", STAGE)


if __name__ == "__main__":
    unittest.main()
