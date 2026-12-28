from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp705.ps1"


class Wp870BoundedSoundRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_native_world_marker_parses_positive_counts_numerically(self) -> None:
        self.assertIn("function Test-NativeWorldMarker", self.runner)
        self.assertIn("submitted=(?<submitted>[0-9]+)", self.runner)
        self.assertIn("geometry_uploads=(?<uploads>[0-9]+)", self.runner)
        self.assertIn("Groups['submitted'].Value -gt 0", self.runner)
        self.assertIn("Groups['uploads'].Value -gt 0", self.runner)
        self.assertNotIn("submitted=1*geometry_uploads=1", self.runner)

    def test_recovered_enomem_remains_telemetry_but_not_terminal(self) -> None:
        self.assertIn("$cellEnomemLines", self.runner)
        self.assertIn("$cellEnomemRecovered", self.runner)
        self.assertIn("$cellEnomemLines.Count -gt 0", self.runner)
        self.assertIn("-and $nativeWorldActiveObserved", self.runner)
        self.assertIn("cell_enomem_lines = $cellEnomemLines.Count", self.runner)
        self.assertIn(
            "cell_enomem_recovered_after_native_world = $cellEnomemRecovered",
            self.runner,
        )
        self.assertIn("-not $cellEnomemRecovered", self.runner)


if __name__ == "__main__":
    unittest.main()
