from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp865OpenalVoiceBudgetTest(unittest.TestCase):
    def test_ps3_budget_is_platform_scoped_and_reconnect_safe(self) -> None:
        patch = (
            ROOT
            / "overlays"
            / "openal-soft-1.23.1"
            / "wp865-ps3-voice-budget.patch"
        ).read_text(encoding="utf-8")
        self.assertGreaterEqual(patch.count("#ifdef __PSL1GHT__"), 5)
        self.assertIn("allocVoices(8)", patch)
        self.assertIn("numMono = 16", patch)
        self.assertIn("std::max<size_t>(8", patch)
        self.assertIn("constexpr size_t clustersize{8}", patch)
        self.assertIn("RingBuffer::Create(31", patch)
        self.assertIn("allocVoices(256)", patch)

    def test_pinned_dependency_replay_applies_followup_budget(self) -> None:
        script = (ROOT / "scripts" / "test-openal-wp445.sh").read_text(
            encoding="utf-8"
        )
        self.assertIn("wp865-ps3-voice-budget.patch", script)
        self.assertIn("apply --check \"${voice_budget_patch}\"", script)
        self.assertIn("allocVoices(8)", script)


if __name__ == "__main__":
    unittest.main()
