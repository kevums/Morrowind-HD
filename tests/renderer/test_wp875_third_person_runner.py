from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts/run-owned-goty-third-person-rpcs3-wp875.ps1"


class Wp875ThirdPersonRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_gate_requires_the_ordered_native_third_person_transition(self) -> None:
        for marker in (
            "CAMERA_AUTOMATION schema=1 stage=triggered mode=third_person",
            "CAMERA_VIEW_CHANGE schema=1 stage=begin mode=third_person",
            "NPC_VIEW_CHANGE schema=1 stage=begin old=1 new=0",
            "NPC_VIEW_CHANGE schema=1 stage=old_parts_releasing",
            "CAMERA_VIEW_CHANGE schema=1 stage=animation_ready mode=third_person",
            "CAMERA_VIEW_CHANGE schema=1 stage=tracking_node_ready mode=third_person",
            "CAMERA_VIEW_CHANGE schema=1 stage=complete mode=third_person",
            "NPC_VIEW_CHANGE schema=1 stage=rebuild_complete",
        ):
            self.assertIn(marker, self.runner)
        self.assertIn("$orderedTransition", self.runner)

    def test_caught_bad_alloc_is_terminal_for_this_gate(self) -> None:
        self.assertIn("Error in frame: std::bad_alloc", self.runner)
        self.assertIn("OPENMW_PS3_(CAMERA|RENDERING|WORLD|FRAME)_BAD_ALLOC", self.runner)
        self.assertIn("$badAllocLines.Count -eq 0", self.runner)
        self.assertIn("$badAllocSource = if ($ttyText)", self.runner)
        self.assertIn("third_person_bad_alloc_count_source", self.runner)

    def test_ordered_gate_uses_one_log_stream_without_mirror_wraparound(self) -> None:
        self.assertIn(
            "$capturedText = if ($ttyText) { $ttyText } else { $rpcs3Text }",
            self.runner,
        )
        self.assertNotIn('@($ttyText, $rpcs3Text) -join', self.runner)


if __name__ == "__main__":
    unittest.main()
