from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1159PreGameGateSnapshotTest(unittest.TestCase):
    def test_gate_snapshots_overwrite_the_proven_root_file(self) -> None:
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        match = re.search(r"return (\d+);", source[source.index("parseOptionsBatchVariant"):])
        self.assertIsNotNone(match)
        self.assertGreaterEqual(int(match.group(1)), 1159)
        self.assertIn("OPENMW_PS3_PREGAME_GATE schema=", source)
        self.assertIn('std::fopen(InstalledRuntimeTracePath, "wb")', source)
        for phase in range(1, 5):
            self.assertIn(f"writePreGameGateSnapshot({phase}, preGame", source)
        self.assertNotIn("std::fflush(file)", source)
        self.assertNotIn("openmw_ps3_wp942_engine_trace.txt", source)

    def test_only_the_core_pregame_handoff_is_fatal(self) -> None:
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        self.assertIn("const bool preGameReady = coreReady && published;", source)
        self.assertIn("if (!preGameReady)", source)
        self.assertNotIn("if (!preGameReady || !preGameMarker)", source)
        self.assertIn(
            "Performance telemetry and a diagnostic marker must not prevent",
            source,
        )

    def test_snapshot_records_every_gate_predicate(self) -> None:
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        for field in (
            "status=%u",
            "selector=%u",
            "display=%u",
            "rsx=%u",
            "config=%u",
            "core=%u",
            "published=%u",
            "binding_ready=%u",
            "generation=%u",
            "display_plan=%u",
            "performance=%u",
            "marker=%u",
        ):
            self.assertIn(field, source)

    def test_rpcs3_stage_and_runner_pin_the_exact_image(self) -> None:
        stage = (
            ROOT / "scripts/stage-pregame-gate-rpcs3-wp1159.ps1"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT / "scripts/run-pregame-gate-rpcs3-wp1159.ps1"
        ).read_text(encoding="utf-8")
        expected = (
            "75dfaf9b370a1dbba4b6635bb84c0f4d"
            "d4816125c4ae57a40a061ee6988f0e30"
        )
        self.assertIn(expected, stage)
        self.assertIn("WP-1159-PREGAME-GATE-SNAPSHOT", stage)
        self.assertIn("Interpreter (static)", runner)
        self.assertIn("wp1159_gate_snapshot_passed", runner)
        self.assertIn("wp1159_physical_ps3_claimed = $false", runner)


if __name__ == "__main__":
    unittest.main()
