from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INSTALLED_ROOT = "/dev_hdd0/game/OMWP00010/USRDIR"
EBOOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1143-installed-title-runtime-root-nativepack-v1/EBOOT.BIN"
)
EVIDENCE = ROOT / (
    "reports/runtime/wp1143-installed-title-runtime-root-rpcs3-0002"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class Wp1143InstalledTitleRuntimeRootTest(unittest.TestCase):
    def test_ps3_platform_sources_no_longer_use_development_root(self) -> None:
        paths = list((ROOT / "platform/ps3").rglob("*.cpp"))
        paths.extend((ROOT / "platform/ps3").rglob("*.hpp"))
        text = "\n".join(path.read_text(encoding="utf-8") for path in paths)
        self.assertNotIn("/app_home", text)
        self.assertIn(INSTALLED_ROOT, text)
        self.assertIn("openmw_ps3_wp1143_installed_runtime_root.txt", text)

    def test_cumulative_source_and_sdl_transforms_are_pinned(self) -> None:
        transform = (
            ROOT / "scripts/apply-openmw-installed-title-runtime-root-wp1143.sh"
        ).read_text(encoding="utf-8")
        sdl = (
            ROOT
            / "overlays/sdl2-psl1ght-2.31.0/"
            "wp1143-installed-title-runtime-root.patch"
        ).read_text(encoding="utf-8")
        for token in (
            'installed_root="/dev_hdd0/game/OMWP00010/USRDIR"',
            "expected_files=14",
            "expected_occurrences=54",
        ):
            self.assertIn(token, transform)
        self.assertIn(INSTALLED_ROOT, sdl)

    def test_nativepack_has_the_accepted_image(self) -> None:
        self.assertEqual(EBOOT.stat().st_size, 18472448)
        self.assertEqual(
            sha256_file(EBOOT),
            "e4b86d41cd977a3f7ca76d1527b2abb50c724b1bca864d98ed68fd83bcec55e0",
        )
        packager = (
            ROOT / "scripts/package-openmw-nativepack-wp1143.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("WP1143 image still contains the development-only /app_home root", packager)
        self.assertIn("OpenMWPS3::Tes3mp", packager)

    def test_installed_layout_rpcs3_gate_passed_without_physical_claim(self) -> None:
        result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8-sig"))
        trace = (EVIDENCE / "guest-installed-runtime-root.txt").read_text(
            encoding="utf-8"
        )
        self.assertTrue(result["passed"])
        self.assertTrue(result["wp1143_installed_title_layout"])
        self.assertTrue(result["wp1143_runtime_root_trace_passed"])
        self.assertTrue(result["renderer_handoff_ready"])
        self.assertTrue(result["engine_loop_observed"])
        self.assertTrue(result["required_content_loaded"])
        self.assertEqual(result["fatal_lines"], 0)
        self.assertFalse(result["physical_ps3_evidence"])
        for token in (
            f"root={INSTALLED_ROOT}",
            "defaults=1 defaults_bytes=61004",
            "config=1 config_bytes=29785",
            "resources_version=1 resources_version_bytes=89",
            "morrowind=1 morrowind_bytes=79837557",
        ):
            self.assertIn(token, trace)


if __name__ == "__main__":
    unittest.main()
