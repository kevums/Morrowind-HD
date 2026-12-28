import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1229-ps3-texture-miss-format-profile.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-texture-miss-format-profile-wp1229.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-texture-miss-format-profile-nativepack-wp1229.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-texture-miss-format-profile-rpcs3-wp1229.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-texture-miss-format-profile-rpcs3-wp1229.ps1").read_text(encoding="utf-8")


class TextureMissFormatProfileTests(unittest.TestCase):
    def test_probe_is_bounded_to_existing_distant_timing_context(self):
        self.assertIn("OPENMW_PS3_WP1229_TEXTURE_MISS_PROFILE schema=1", PATCH)
        self.assertIn("mPs3Timing->mSample", PATCH)
        self.assertIn("else\n+                {", PATCH)

    def test_probe_records_format_layout_and_cost_without_policy_change(self):
        for field in (
            "path_fnv1a64=%016llx", "ext=%u", "decode_us=%llu", "vfs_us=%llu", "bytes=%llu",
            "width=%u", "height=%u", "depth=%u", "pixel=%u", "internal=%u", "type=%u",
            "compressed=%d", "mips=%u",
        ):
            self.assertIn(field, PATCH)
        self.assertNotIn("setResizeNonPowerOfTwoHint", PATCH)
        self.assertNotIn("unrefImageDataAfterApply", PATCH)

    def test_build_and_nativepack_keep_diagnostic_boundaries(self):
        self.assertIn("apply-openmw-image-load-phase-timing-wp1228.sh", BUILD)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_runtime_gate_requires_exact_miss_and_phase_accounting(self):
        self.assertIn("WP-1229-TEXTURE-MISS-FORMAT-PROFILE-DIAGNOSTIC", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$uniquePaths.Count -eq 42", RUN)
        self.assertIn("$longboat.Count -eq 10", RUN)
        self.assertIn("$decodeUs -eq [long]$result.image_decode_us", RUN)


if __name__ == "__main__":
    unittest.main()
