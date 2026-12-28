from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp545-single-rsx-context-handoff.json"
REPORT = ROOT / "reports" / "dependencies" / "wp545-single-rsx-context-handoff.md"
CONTEXT = ROOT / "platform" / "ps3" / "rsx" / "RsxContext.hpp"
DISPLAY = ROOT / "platform" / "ps3" / "frontend" / "Ps3CpuDisplay.cpp"
PREGAME = ROOT / "platform" / "ps3" / "frontend" / "Ps3PreGameRuntime.cpp"
DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
BOOTSTRAP = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp545.ps1"
ADR = ROOT / "docs" / "adr" / "0063-transfer-one-rsx-context-and-separate-post-shell-stability.md"
README = ROOT / "README.md"
RUNTIME_ROOT = ROOT / "reports" / "runtime"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp545SingleRsxContextEvidenceTest(unittest.TestCase):
    def test_wp545_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        context = CONTEXT.read_text(encoding="utf-8")
        display = DISPLAY.read_text(encoding="utf-8")
        pregame = PREGAME.read_text(encoding="utf-8")
        device = DEVICE.read_text(encoding="utf-8")
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        runner = RUNNER.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-545")
        for key, path in {
            "rpcs3_runner": RUNNER,
        }.items():
            certificate = evidence["implementation"][key]
            self.assertEqual(path.stat().st_size, certificate["bytes"])
            self.assertEqual(sha256(path), certificate["sha256"])

        self.assertRegex(
            context,
            r"ContextCommandBufferBytes\s*=\s*1024U \* 1024U",
        )
        self.assertRegex(
            context,
            r"ContextHostMemoryBytes\s*=\s*2U \* 1024U \* 1024U",
        )
        self.assertEqual(evidence["implementation"]["host_memory_bytes"], 33554432)
        self.assertIn("bool ready() const noexcept", context)
        self.assertIn("Ps3CpuDisplay::releaseRsxContext", display)
        self.assertIn("result.rsxContext = display.releaseRsxContext()", pregame)
        self.assertIn("RsxRenderDevice::adoptRsxContext", device)
        self.assertIn("if (mContext == nullptr)", device)
        self.assertIn("runtime.device.adoptRsxContext(preGame.rsxContext)", bootstrap)
        self.assertIn("schema=5", bootstrap)
        self.assertLess(
            bootstrap.index("const bool shellRuntimeReady"),
            bootstrap.index("writeMarker(EntryMarkerPath, EntryMarker)"),
        )

        for token in (
            "complete_game_shell_observed",
            "post_shell_stability_observed",
            "rsx_context_handoff_observed",
            "strict_shell_gate_passed",
            "exit 1",
        ):
            self.assertIn(token, runner)

        diagnostic = evidence["diagnostic_v078"]
        self.assertEqual(
            diagnostic["debug_elf"]["sha256"],
            diagnostic["debug_elf"]["noop_rebuild_sha256"],
        )
        self.assertEqual(diagnostic["debug_elf"]["bytes"], 979022352)
        package = diagnostic["rolling_package"]
        self.assertEqual(package["eboot"]["bytes"], 18336416)
        self.assertEqual(package["finalized_package"]["bytes"], 18338032)
        self.assertFalse(evidence["production_build"]["pregame_automation"])

        controlled = evidence["controlled_runs"]
        self.assertEqual(controlled["common"]["rsx_memory_allocations"], 1)
        self.assertTrue(controlled["common"]["schema5_all_readiness_fields"])
        self.assertTrue(controlled["common"]["complete_shell_readiness_observed"])
        self.assertFalse(controlled["common"]["post_shell_stability_observed"])
        for name in ("rpcs3_0030", "rpcs3_0042"):
            runtime_dir = RUNTIME_ROOT / Path(controlled[name]["evidence_directory"]).name
            result = json.loads((runtime_dir / "result.json").read_text(encoding="utf-8"))
            tty = (runtime_dir / "TTY.log").read_text(encoding="utf-8")
            log = (runtime_dir / "RPCS3.log").read_text(encoding="utf-8")
            self.assertTrue(result["stage_trace_complete"])
            self.assertTrue(result["schema5_shell_status_observed"])
            self.assertTrue(result["rsx_context_handoff_observed"])
            self.assertTrue(result["native_rsx_device_observed"])
            self.assertTrue(result["native_rsx_sink_observed"])
            self.assertTrue(result["frame_lifecycle_observed"])
            self.assertTrue(result["native_marker_files_observed"])
            self.assertFalse(result["rsx_cell_enomem_observed"])
            self.assertEqual(result["fatal_lines"], 1)
            self.assertEqual(log.count("size=0xf900000"), 1)
            self.assertNotIn("CELL_ENOMEM", log)
            self.assertIn("rsx_context_handoff=1", tty)
            self.assertIn("surface=1280x720", tty)
            self.assertIn("Access violation reading location 0x8", log)

        for directory, hashes in evidence["runtime_evidence_sha256"].items():
            runtime_dir = RUNTIME_ROOT / directory
            for name, expected in hashes.items():
                hash_fn = sha256 if name in {"RPCS3.log", "TTY.log"} else sha256_lf
                self.assertEqual(hash_fn(runtime_dir / name), expected)

        failure = evidence["post_shell_failure_localization"]
        self.assertEqual(failure["symbol"], "__libc_lock_acquire_recursive")
        self.assertEqual(failure["runtime_r2"], "0x031f1400")
        self.assertEqual(failure["newlib_descriptor_toc"], "0x031e1600")
        self.assertTrue(failure["observed_on_both_rpcs3_versions"])

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["single_process_rsx_context_transferred"])
        self.assertTrue(boundary["complete_game_shell_readiness_observed"])
        self.assertFalse(boundary["post_shell_stability_observed"])
        self.assertFalse(boundary["live_gameplay_observed"])
        self.assertIn("complete shell readiness, not stable gameplay", report)
        self.assertIn("separate post-shell stability", ADR.read_text(encoding="utf-8"))
        self.assertIn("WP-545", README.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
