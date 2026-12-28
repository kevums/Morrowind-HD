from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "run-owned-goty-gameplay-motion-rpcs3-wp888.ps1"


class Wp888GameplayMotionRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_gate_inherits_every_third_person_requirement(self) -> None:
        self.assertIn("run-owned-goty-third-person-rpcs3-wp875.ps1", self.runner)
        self.assertIn("wp875_gate_passed", self.runner)
        self.assertIn("$baseExitCode -eq 0", self.runner)

    def test_gate_requires_real_controls_displacement(self) -> None:
        self.assertIn("stage=begin source=lua_controls", self.runner)
        self.assertIn("stage=complete source=lua_controls", self.runner)
        self.assertIn("$displacement -ge 1.0", self.runner)
        self.assertIn("$maxDistance -ge 1.0", self.runner)
        self.assertIn("gameplay_motion_direct_position_write = $false", self.runner)

    def test_gate_requires_native_world_presentation_after_motion(self) -> None:
        self.assertIn("$postMotionText", self.runner)
        self.assertIn("OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented", self.runner)
        self.assertIn("$postMotionFrameWorldDraws -gt 0", self.runner)
        self.assertIn("$orderedMotion", self.runner)

    def test_gate_uses_one_log_stream_and_rejects_lua_errors(self) -> None:
        self.assertIn(
            "$capturedText = if ($ttyText) { $ttyText } else { $rpcs3Text }",
            self.runner,
        )
        self.assertIn("$luaErrorLines.Count -eq 0", self.runner)
        self.assertIn("$voidResetLines.Count -eq 0", self.runner)


if __name__ == "__main__":
    unittest.main()
