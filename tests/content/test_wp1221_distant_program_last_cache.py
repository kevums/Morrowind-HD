import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1221-ps3-distant-program-last-cache.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-distant-program-last-cache-wp1221.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-distant-program-last-cache-nativepack-wp1221.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-distant-program-last-cache-rpcs3-wp1221.ps1").read_text(encoding="utf-8")


class DistantProgramLastCacheTests(unittest.TestCase):
    def test_cache_is_ps3_distant_only(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("setPs3DistantProgramCacheEnabled(ps3DistantTrace)", PATCH)
        self.assertIn("mPs3DistantProgramCacheEnabled", PATCH)

    def test_hit_requires_exact_shader_key(self):
        self.assertIn("shaderPrefix == mPs3LastShaderPrefix", PATCH)
        self.assertIn("defineMap == mPs3LastDefines", PATCH)
        self.assertIn("program = mPs3LastProgram", PATCH)
        self.assertIn("mPs3LastProgram = program", PATCH)

    def test_misses_keep_authoritative_shader_manager_path(self):
        self.assertIn("program = mShaderManager.getProgram(shaderPrefix, defineMap, mProgramTemplate)", PATCH)
        self.assertIn("programCacheHits", PATCH)
        self.assertIn("programCacheMisses", PATCH)
        self.assertIn("OPENMW_PS3_WP1221_DISTANT_PROGRAM_CACHE schema=1", PATCH)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)


if __name__ == "__main__":
    unittest.main()
