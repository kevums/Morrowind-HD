from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp530-startup-stage-trace.json"
REPORT = ROOT / "reports" / "dependencies" / "wp530-startup-stage-trace.md"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp530-startup-stage-trace.patch"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp530.ps1"
HEADER = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.hpp"
SOURCE = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
ADR = ROOT / "docs" / "adr" / "0060-ordered-application-startup-trace.md"
HARDWARE = ROOT / "docs" / "wp530-hardware-startup-stage-check.md"
RUNTIME_ROOT = ROOT / "reports" / "runtime"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp530StartupStageTraceEvidenceTest(unittest.TestCase):
    def test_wp530_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        overlay = OVERLAY.read_text(encoding="utf-8")
        runner = RUNNER.read_text(encoding="utf-8")
        header = HEADER.read_text(encoding="utf-8")
        source = SOURCE.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        hardware = HARDWARE.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-530")
        instrumentation = evidence["instrumentation"]
        self.assertEqual(sha256(OVERLAY), instrumentation["overlay"]["sha256"])
        self.assertEqual(sha256(RUNNER), instrumentation["runner"]["sha256"])
        self.assertEqual(
            [stage["sequence"] for stage in instrumentation["stage_order"]],
            [1, 2, 3, 4, 5, 6],
        )
        self.assertEqual(
            [stage["name"] for stage in instrumentation["stage_order"]],
            [
                "main_entered",
                "game_shell_begin",
                "pregame_enter",
                "pregame_return",
                "pregame_ready",
                "renderer_handoff",
            ],
        )
        self.assertTrue(instrumentation["production_success_marker_unchanged"])
        self.assertTrue(instrumentation["success_marker_occurs_after_pregame"])

        for token in (
            "MainEntered = 1",
            "GameShellBegin = 2",
            "PreGameEnter = 3",
            "PreGameReturn = 4",
            "PreGameReady = 5",
            "RendererHandoff = 6",
        ):
            self.assertIn(token, header)
        for token in (
            'StartupTracePath',
            'std::fopen(StartupTracePath, "ab")',
            "recordStartupStage(StartupStage::GameShellBegin)",
            "recordStartupStage(StartupStage::PreGameEnter)",
            "recordStartupStage(StartupStage::PreGameReturn)",
            "recordStartupStage(StartupStage::PreGameReady)",
            "recordStartupStage(StartupStage::RendererHandoff)",
        ):
            self.assertIn(token, source)
        self.assertIn("StartupStage::MainEntered", overlay)

        for token in (
            "run-game-shell-rpcs3-wp470.ps1",
            "ContinuePastLoaderBoundary",
            "openmw_ps3_wp530_startup_trace.txt",
            "application_main_observed",
            "pregame_enter_observed",
            "renderer_handoff_observed",
            "exit $baseExitCode",
        ):
            self.assertIn(token, runner)

        final = evidence["compact_inline_v074"]
        delta = final["delta_from_v073"]
        self.assertEqual(final["debug_elf"]["bytes"] - 979016488, delta["debug_elf_bytes"])
        self.assertEqual(final["loadable"]["text_bytes"] - 53227999, delta["loadable_text_bytes"])
        self.assertEqual(final["loadable"]["data_bytes"] - 2353522, delta["loadable_data_bytes"])
        self.assertEqual(final["elf_text_section_bytes"] - 39520256, delta["elf_text_section_bytes"])
        self.assertEqual(
            final["debug_elf"]["sha256"],
            final["debug_elf"]["noop_rebuild_sha256"],
        )
        self.assertEqual(final["rolling_package"]["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(final["rolling_package"]["finalized_package"]["bytes"], 18337264)
        self.assertIn("OpenMWPS3::GameShell::recordStartupStage(OpenMWPS3::GameShell::StartupStage)", final["linked_symbols"])

        controlled = evidence["controlled_runs"]
        self.assertEqual(controlled["common"]["decoder"], "Interpreter (static)")
        self.assertFalse(controlled["common"]["loader_boundary_is_success"])
        for name in ("rpcs3_0030", "rpcs3_0042"):
            run = controlled[name]
            self.assertTrue(run["loader_boundary_observed"])
            self.assertFalse(run["startup_trace_observed"])
            self.assertFalse(run["application_main_observed"])
            self.assertFalse(run["production_marker_observed"])
            self.assertTrue(run["timed_out"])
            self.assertEqual(run["fatal_lines"], 0)

        for directory, hashes in evidence["runtime_evidence_sha256"].items():
            runtime_dir = RUNTIME_ROOT / directory
            for name, expected in hashes.items():
                hash_fn = sha256_lf if name in {"result.json", "result.txt"} else sha256
                self.assertEqual(hash_fn(runtime_dir / name), expected)
            log = (runtime_dir / "RPCS3.log").read_text(encoding="utf-8")
            tty = (runtime_dir / "TTY.log").read_text(encoding="utf-8")
            result = json.loads((runtime_dir / "result.json").read_text(encoding="utf-8"))
            self.assertIn("_sysProcessElf", log)
            self.assertNotIn("OPENMW_PS3_STARTUP_STAGE", log)
            self.assertEqual(tty, "")
            self.assertFalse(result["startup_trace_observed"])
            self.assertFalse(result["application_main_observed"])

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["rpcs3_static_loader_boundary_observed"])
        for key in (
            "startup_trace_observed",
            "complete_shell_openmw_main_observed",
            "production_marker_observed",
            "live_game_shell_observed",
            "live_gameplay_observed",
            "physical_console_entry_proved",
            "absence_of_trace_proves_main_cannot_execute",
        ):
            self.assertFalse(boundary[key])

        self.assertIn("not proof", report)
        self.assertIn("negative observations", adr)
        self.assertIn("| 1 | OpenMW `main` entered |", hardware)
        self.assertIn(instrumentation["success_marker"], hardware)


if __name__ == "__main__":
    unittest.main()
