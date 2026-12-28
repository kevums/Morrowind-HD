from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp805OwnedGotyNativeWorldRunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = (
            ROOT / "scripts/run-owned-goty-native-world-rpcs3-wp805.ps1"
        ).read_text(encoding="utf-8")

    def test_runner_composes_the_full_wp800_pixel_gate(self) -> None:
        self.assertIn("run-native-world-frame-readback-rpcs3-wp800.ps1", self.runner)
        self.assertIn("[bool]$result.wp800_gate_passed", self.runner)
        self.assertIn("native_world_readback_passed", self.runner)

    def test_runner_uses_morrowind_as_the_base_content_gate(self) -> None:
        self.assertIn("'-RequiredContentFile', 'Morrowind.esm'", self.runner)
        self.assertIn("wp800_base_gate_passed", self.runner)

    def test_runner_forwards_the_session_mode(self) -> None:
        self.assertIn("[ValidateSet('Tes3mp', 'SinglePlayer')]", self.runner)
        self.assertIn("'-ExpectedSessionMode', $ExpectedSessionMode", self.runner)

    def test_runner_requires_all_three_goty_masters_and_no_smoke_content(self) -> None:
        for master in ("Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"):
            self.assertIn(f"Loading content file {master}", self.runner)
        self.assertIn("OpenMWPS3Smoke.omwgame", self.runner)
        self.assertIn("owned_goty_all_masters_loaded", self.runner)
        self.assertIn("synthetic_smoke_content_absent", self.runner)

    def test_runner_promotes_only_the_complete_owned_world_result(self) -> None:
        self.assertIn("$result.work_package = 'WP-805'", self.runner)
        self.assertIn("wp805_gate_passed", self.runner)
        self.assertIn("$result.passed = $gatePassed", self.runner)


if __name__ == "__main__":
    unittest.main()
