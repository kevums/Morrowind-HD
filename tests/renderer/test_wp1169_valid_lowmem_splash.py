from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


class ValidLowMemorySplashWp1169Test(unittest.TestCase):
    def test_fixture_is_an_osg_readable_tga2_stream(self) -> None:
        fixture = stage_wp805.PS3_LOW_MEMORY_SPLASH_TGA
        self.assertEqual(len(fixture), 47)
        self.assertEqual(fixture[:3], b"\0\0\2")
        self.assertEqual(fixture[12:18], b"\1\0\1\0\x18\0")
        self.assertEqual(fixture[18:21], b"\x10\x10\x10")
        self.assertEqual(fixture[-26:-18], b"\0" * 8)
        self.assertEqual(fixture[-18:], b"TRUEVISION-XFILE.\0")
        self.assertEqual(
            hashlib.sha256(fixture).hexdigest(),
            "f95abf0f198e9cee2b4385de0f0fdb941fdd1949784bd60abb444c17fd36e1b9",
        )

    def test_osg_contract_decodes_the_exact_low_memory_fixture(self) -> None:
        source = (ROOT / "platform/ps3/deps/OsgPluginsContract.cpp").read_text(
            encoding="utf-8"
        )
        self.assertIn("bool lowMemoryTgaFixtureRead()", source)
        self.assertIn("static_assert(sizeof(fixture) == 47)", source)
        self.assertIn("&& lowMemoryTgaFixtureRead()", source)

    def test_stage_and_runner_keep_the_claim_at_emulator_scope(self) -> None:
        stage = (ROOT / "scripts/stage-valid-lowmem-splash-rpcs3-wp1169.ps1").read_text(
            encoding="utf-8"
        )
        runner = (ROOT / "scripts/run-valid-lowmem-splash-rpcs3-wp1169.ps1").read_text(
            encoding="utf-8"
        )
        self.assertIn("low_memory_splash_bytes_each = 47", stage)
        self.assertIn("physical_ps3_evidence = $false", stage)
        self.assertIn("Error loading splash/", runner)
        self.assertIn("Loading cell Imperial Prison Ship", runner)
        self.assertIn("wp1169_physical_ps3_claimed = $false", runner)

    def test_report_preserves_the_correct_physical_route_boundary(self) -> None:
        report = json.loads(
            (ROOT / "reports/renderer/wp1169-valid-low-memory-splash.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["source_physical_milestone"]["new_game"]["result"], "did_not_complete")
        self.assertIn(
            "reached ship gameplay",
            report["source_physical_milestone"]["load_game"]["result"],
        )
        self.assertTrue(report["validation"]["rpcs3"]["passed"])
        self.assertFalse(report["validation"]["rpcs3"]["physical_ps3_evidence"])
        for value in report["evidence_boundary"].values():
            self.assertFalse(value)


if __name__ == "__main__":
    unittest.main()
