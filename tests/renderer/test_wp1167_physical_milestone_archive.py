from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1167PhysicalMilestoneArchiveTest(unittest.TestCase):
    def test_archiver_pins_the_exact_wp1166_installer(self) -> None:
        script = (
            ROOT / "scripts/archive-wp1166-physical-milestone.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("wp1166-v1.97-physical-menu-gameplay-baseline", script)
        self.assertIn(
            "47467c599b8b5c5255eaf1ed557ffedbce7f9c76c844e1fcc649be333c17b30d",
            script,
        )
        self.assertIn("installer_identical_to_wp1166_validated_update", script)
        self.assertIn("BackendRejected", script)

    def test_milestone_keeps_the_evidence_boundary_explicit(self) -> None:
        script = (
            ROOT / "scripts/archive-wp1166-physical-milestone.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("correctly_rendered_in_game_geometry_observed = $false", script)
        self.assertIn("single_player_fully_functional = $false", script)
        self.assertIn("tes3mp_tested = $false", script)
        self.assertIn("magenta_rendering_defect_open = $true", script)


if __name__ == "__main__":
    unittest.main()
