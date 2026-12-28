from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/renderer/wp665-combined-load-performance.json"


class Wp665CombinedLoadPerformanceEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.policy = (
            ROOT / "platform/ps3/renderer/CombinedLoadPerformancePolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.telemetry = (
            ROOT / "platform/ps3/renderer/CombinedLoadPerformanceTelemetry.hpp"
        ).read_text(encoding="utf-8")
        cls.input_runtime = (
            ROOT / "platform/ps3/input/Ps3OpenMwInputRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.probe = (
            ROOT / "platform/ps3/rsx/combined_load_probe_main.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-probe-rpcs3.ps1").read_text(
            encoding="utf-8"
        )
        cls.analyzer = (ROOT / "tools/analyze_wp665_combined_load.py").read_text(
            encoding="utf-8"
        )

    def test_exact_maximum_configuration_and_budgets(self) -> None:
        contract = self.evidence["maximum_load_contract"]
        self.assertEqual(contract["input_profile"], "dual_move")
        self.assertEqual(contract["tracked_hands"], 2)
        self.assertEqual(contract["stereo_pairs_per_second"], 30)
        self.assertEqual(contract["pair_budget_microseconds"], 33_334)
        self.assertEqual(contract["input_update_budget_microseconds"], 8_000)
        self.assertIn("CombinedLoadInputProfile::DualMove", self.policy)
        self.assertIn("configuration.stereoMode", self.policy)
        self.assertIn("StereoPresentationMode::SideBySide", self.policy)

    def test_runtime_joins_fresh_input_frame_and_cadence(self) -> None:
        joined = self.evidence["joined_measurement"]
        self.assertTrue(all(joined.values()))
        for token in (
            "consumedInputSequence",
            "previousPresentUsecs",
            "lastCadenceMissedSlots",
            "recordCombinedLoadFramePresent",
            "instrumentedIntervalResets",
        ):
            self.assertIn(token, self.telemetry)
        self.assertIn("trackedHandCount(result)", self.input_runtime)

    def test_policy_preserves_required_paths_and_bounds_current_enforcement(self) -> None:
        adaptation = self.evidence["adaptation_policy"]
        self.assertEqual(adaptation["misses_before_downgrade"], 3)
        self.assertEqual(adaptation["clean_pairs_before_recovery"], 120)
        self.assertEqual(
            adaptation["currently_consumed_directives"],
            ["presentation_filter_allowed"],
        )
        self.assertEqual(
            set(adaptation["pending_consumer_integration"]),
            {"shadow_cascade_budget", "distant_terrain_percent_budget"},
        )
        for token in (
            "preserveMoveTracking = true",
            "preserveTrackedHands = true",
            "preserveStereoEyes = true",
            "preserveFixedUi = true",
        ):
            self.assertIn(token, self.policy)
        self.assertIn("performance.presentationFilterAllowed", self.device)

    def test_trace_analyzer_requires_a_clean_ten_minute_run(self) -> None:
        trace = self.evidence["durable_trace"]
        self.assertEqual(trace["long_run_minimum_measured_pairs"], 18_000)
        self.assertEqual(trace["long_run_minimum_minutes_at_30_pairs_per_second"], 10)
        self.assertIn("MINIMUM_ACCEPTANCE_MEASUREMENTS = 18_000", self.analyzer)
        self.assertIn("maximum_load_long_run_floor_accepted", self.analyzer)
        self.assertIn("openmw_ps3_wp665_combined_load.txt", self.device)

    def test_cell_and_rpcs3_plumbing_evidence_is_bounded(self) -> None:
        cell = self.evidence["verification"]["cell_gcc13"]
        self.assertTrue(cell["full_openmw_linked"])
        self.assertEqual(cell["full_openmw_single_toc_margin_bytes"], 14_016)
        runtime = self.evidence["rpcs3"]["runtime_result"]
        self.assertTrue(runtime["passed"])
        self.assertEqual(runtime["surface"], [1920, 1080])
        self.assertEqual(runtime["complete_measurements"], 3)
        self.assertFalse(runtime["required_maximum_load"])
        self.assertEqual(runtime["cadence_missed_slots"], 0)
        self.assertIn("OPENMW_PS3_COMBINED_PROBE_END failures=0", self.probe)
        self.assertIn("'combined'", self.runner)

    def test_wp660_hardware_checkpoint_is_not_superseded(self) -> None:
        checkpoint = self.evidence["current_hardware_checkpoint"]
        package = ROOT / checkpoint["package"]
        self.assertEqual(package.stat().st_size, checkpoint["bytes"])
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            checkpoint["sha256"],
        )
        self.assertEqual(checkpoint["xmb_title"], "OpenMW PS3 WP660 Handoff Trace")
        self.assertFalse(checkpoint["wp665_game_package_created"])
        self.assertEqual(self.evidence["physical_acceptance"]["status"], "pending")

    def test_source_identity_is_tied_to_the_implementation_snapshot(self) -> None:
        snapshot = self.evidence["source_snapshot"]
        for certificate in snapshot["files"].values():
            source = subprocess.check_output(
                ["git", "show", f"{snapshot['commit']}:{certificate['path']}"],
                cwd=ROOT,
            )
            self.assertEqual(len(source), certificate["bytes"])
            self.assertEqual(
                hashlib.sha256(source).hexdigest(), certificate["sha256"]
            )


if __name__ == "__main__":
    unittest.main()
