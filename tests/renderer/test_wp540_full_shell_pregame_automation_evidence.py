from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp540-full-shell-pregame-automation.json"
REPORT = ROOT / "reports" / "dependencies" / "wp540-full-shell-pregame-automation.md"
SOURCE = ROOT / "platform" / "ps3" / "frontend" / "Ps3PreGameRuntime.cpp"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp540-full-shell-pregame-automation.patch"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp540.ps1"
CPU_DISPLAY = ROOT / "platform" / "ps3" / "frontend" / "Ps3CpuDisplay.cpp"
RSX_DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
ADR = ROOT / "docs" / "adr" / "0062-require-complete-shell-status-and-single-rsx-lifetime.md"
README = ROOT / "README.md"
RUNTIME_ROOT = ROOT / "reports" / "runtime"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp540FullShellPreGameAutomationEvidenceTest(unittest.TestCase):
    def test_wp540_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        source = SOURCE.read_text(encoding="utf-8")
        overlay = OVERLAY.read_text(encoding="utf-8")
        runner = RUNNER.read_text(encoding="utf-8")
        cpu_display = CPU_DISPLAY.read_text(encoding="utf-8")
        rsx_device = RSX_DEVICE.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        readme = README.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-540")
        artifacts = {
            "openmw_overlay": OVERLAY,
            "rpcs3_runner": RUNNER,
        }
        for name, path in artifacts.items():
            certificate = evidence["implementation"][name]
            self.assertEqual(path.stat().st_size, certificate["bytes"])
            self.assertEqual(sha256(path), certificate["sha256"])
        source_snapshot = evidence["implementation"]["runtime_source"]
        self.assertEqual(source_snapshot["bytes"], 10951)
        self.assertEqual(
            source_snapshot["sha256"],
            "b1f2fa82af38f2e92ea07202cca5d6b6b6299509584f1341edd33654160caffc",
        )

        for token in (
            "AutomationFocusSessionFrame = 5",
            "AutomationSelectTes3mpFrame = 10",
            "AutomationFocusGraphicsQualityFrame = 30",
            "AutomationFocusFilterFrame = 40",
            "AutomationFocusStartFrame = 60",
            "AutomationConfirmFrame = 90",
            "AutomationTimeoutFrame = 240",
            "page.reset();",
            "padFrame.input.up",
        ):
            self.assertIn(token, source)
        self.assertIn("OPENMW_PS3_PREGAME_AUTOMATION=1", overlay)
        self.assertIn("diagnostic-only", overlay)
        for token in (
            "schema4_shell_status_observed",
            "complete_game_shell_observed",
            "base_marker_false_positive",
            "rsx_cell_enomem_observed",
            "strict_shell_gate_exit_code",
            "exit 1",
        ):
            self.assertIn(token, runner)

        final = evidence["diagnostic_v077"]
        self.assertEqual(final["debug_elf"]["sha256"], final["debug_elf"]["noop_rebuild_sha256"])
        self.assertEqual(final["debug_elf"]["bytes"], 979018128)
        self.assertEqual(final["delta_from_v076"]["loadable_text_bytes"], 64)
        package = final["rolling_package"]
        self.assertEqual(package["eboot"]["bytes"], 18335616)
        self.assertEqual(package["finalized_package"]["bytes"], 18337264)

        self.assertIn("rsxInit(&mContext", cpu_display)
        self.assertIn("rsxInit(&mContext", rsx_device)
        self.assertNotIn("rsxExit", cpu_display)
        failure = evidence["failure_localization"]
        self.assertEqual(failure["pregame_rsx_allocation_hex"], "0xf900000")
        self.assertEqual(failure["second_allocation_result"], "0x80010004 CELL_ENOMEM")
        self.assertTrue(failure["observed_on_both_rpcs3_versions"])

        controlled = evidence["controlled_runs"]
        self.assertEqual(controlled["common"]["decoder"], "Interpreter (static)")
        self.assertFalse(controlled["common"]["strict_shell_gate_passed"])
        self.assertEqual(controlled["common"]["guest_exit_status"], 70)
        for name in ("rpcs3_0030", "rpcs3_0042"):
            run = controlled[name]
            runtime_dir = RUNTIME_ROOT / Path(run["evidence_directory"]).name
            result = json.loads((runtime_dir / "result.json").read_text(encoding="utf-8"))
            tty = (runtime_dir / "TTY.log").read_text(encoding="utf-8")
            log = (runtime_dir / "RPCS3.log").read_text(encoding="utf-8")
            self.assertEqual(result["work_package"], "WP-540")
            self.assertTrue(result["stage_trace_complete"])
            self.assertTrue(result["pregame_saved_exact_record_observed"])
            self.assertTrue(result["legacy_entry_marker_observed"])
            self.assertFalse(result["native_rsx_device_observed"])
            self.assertFalse(result["complete_game_shell_observed"])
            self.assertTrue(result["base_marker_false_positive"])
            self.assertTrue(result["rsx_cell_enomem_observed"])
            self.assertEqual(result["guest_exit_status"], 70)
            self.assertEqual(result["strict_shell_gate_exit_code"], 1)
            self.assertIn("native_rsx_device=0", tty)
            self.assertIn("surface=0x0", tty)
            self.assertEqual(log.count("size=0xf900000"), 2)
            self.assertIn("'sys_rsx_memory_allocate' failed with 0x80010004 : CELL_ENOMEM", log)
            self.assertIn("_sys_process_exit(status=70", log)

        for directory, hashes in evidence["runtime_evidence_sha256"].items():
            runtime_dir = RUNTIME_ROOT / directory
            for name, expected in hashes.items():
                hash_fn = sha256 if name in {"RPCS3.log", "TTY.log"} else sha256_lf
                self.assertEqual(hash_fn(runtime_dir / name), expected)

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["pregame_return_observed"])
        self.assertTrue(boundary["pregame_saved_exact_record_observed"])
        self.assertFalse(boundary["legacy_entry_marker_is_complete_shell_proof"])
        for key in (
            "native_rsx_device_initialized",
            "native_rsx_sink_installed",
            "native_frame_lifecycle_installed",
            "complete_game_shell_observed",
            "live_gameplay_observed",
            "physical_console_entry_proved",
        ):
            self.assertFalse(boundary[key])

        self.assertEqual(evidence["verification"]["renderer_evidence_tests_passed"], 111)
        self.assertIn("localized failure, not a shell success", report)
        self.assertIn("one process-lifetime RSX context", adr)
        self.assertIn("WP-540", readme)


if __name__ == "__main__":
    unittest.main()
