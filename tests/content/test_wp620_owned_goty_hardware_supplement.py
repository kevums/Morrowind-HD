from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "config" / "content-profile-goty-hardware-v1.json"
BUILDER = ROOT / "scripts" / "package-owned-goty-hardware-wp620.sh"
REPORT = ROOT / "reports" / "content" / "wp620-owned-goty-hardware-supplement.json"


class Wp620OwnedGotyHardwareSupplementTest(unittest.TestCase):
    def test_profile_is_owner_only_goty_with_both_expansions(self) -> None:
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["profile_id"], "openmw-ps3-goty-hardware-v1")
        self.assertEqual(
            profile["fallback_archives"],
            ["Morrowind.bsa", "Tribunal.bsa", "Bloodmoon.bsa"],
        )
        self.assertEqual(len(profile["components"]), 1)
        goty = profile["components"][0]
        self.assertEqual(goty["id"], "goty")
        self.assertEqual(goty["distribution"], "user_supplied_only")
        self.assertEqual(
            goty["content"],
            ["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"],
        )

    def test_builder_pins_source_and_preserves_rolling_engine_update(self) -> None:
        builder = BUILDER.read_text(encoding="utf-8")
        for token in (
            "reports/content/wp515-local-goty-content-audit.json",
            'for field in ("files", "bytes", "tree_sha256", "required_goty_files")',
            "--data-path /app_home/userdata/openmw/owned-goty-v1/content",
            "USRDIR/config/openmw/openmw.cfg",
            "USRDIR/userdata/openmw/owned-goty-v1",
            '--title "OpenMW PS3 Game Shell"',
            "Owner content supplement must not replace EBOOT.BIN",
            "UP0001-OMWP00010_00-0000000000000000",
            "package_finalize",
            "tools/optimize_ps3_pkg.py",
            'PYTHONPATH="${PS3_HOST_TOOLS}',
            "tools/verify_ps3_raw_pkg.py",
            "tools/verify_ps3_installed_content_layout.py",
            "OPENMW_PS3_ENGINE_STAGE",
            "INSTALLED-LAYOUT-VERIFICATION.json",
            "BUILD-INPUT-SHA256SUMS",
            "--payload-manifest",
            "openmw-goty.cfg",
            "--expected-items 7347",
            "--expected-files 7216",
            "--expected-directories 131",
            "--forbid-path /USRDIR/EBOOT.BIN",
            'rm -rf "${temporary_root}"',
            "stage_removed=1",
        ):
            self.assertIn(token, builder)
        self.assertNotIn("make_self", builder)
        self.assertNotIn("USRDIR/EBOOT.BIN\" \"${final_pkg}", builder)

    def test_report_records_owner_only_package_boundary(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertTrue(report["distribution"]["owner_only"])
        self.assertFalse(report["distribution"]["redistributable"])
        self.assertEqual(report["owned_source"]["files"], 7212)
        self.assertEqual(report["raw_package_verification"]["items"], 7347)
        self.assertTrue(report["raw_package_verification"]["eboot_absent"])
        self.assertTrue(report["installed_layout_verification"]["verified"])
        self.assertTrue(
            report["installed_layout_verification"]["engine_eboot_preserved"]
        )
        self.assertEqual(
            report["installed_layout_verification"]["unexpected_engine_path_collisions"],
            [],
        )
        self.assertFalse(report["runtime_layout"]["replaces_eboot"])
        self.assertFalse(report["hardware_acceptance"]["title_menu_confirmed"])


if __name__ == "__main__":
    unittest.main()
