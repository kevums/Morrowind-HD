from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp535-early-runtime-init.json"
REPORT = ROOT / "reports" / "dependencies" / "wp535-early-runtime-init.md"
PSL1GHT_PATCH = ROOT / "overlays" / "psl1ght-e965e3d8" / "wp535-early-runtime-init.patch"
NEWLIB_PATCH = ROOT / "overlays" / "ps3toolchain-da9c7f75" / "wp535-early-newlib-lock-init.patch"
OPENMW_PATCH = ROOT / "overlays" / "openmw-0.51.0" / "wp535-early-runtime-init.patch"
BUILDER = ROOT / "scripts" / "build-early-runtime-prefix-wp535.sh"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp535.ps1"
ADR = ROOT / "docs" / "adr" / "0061-order-ps3-runtime-before-cxx-globals.md"
HARDWARE = ROOT / "docs" / "wp535-hardware-runtime-entry-check.md"
README = ROOT / "README.md"
RUNTIME_ROOT = ROOT / "reports" / "runtime"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp535EarlyRuntimeInitEvidenceTest(unittest.TestCase):
    def test_wp535_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        psl1ght_patch = PSL1GHT_PATCH.read_text(encoding="utf-8")
        newlib_patch = NEWLIB_PATCH.read_text(encoding="utf-8")
        openmw_patch = OPENMW_PATCH.read_text(encoding="utf-8")
        builder = BUILDER.read_text(encoding="utf-8")
        runner = RUNNER.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        hardware = HARDWARE.read_text(encoding="utf-8")
        readme = README.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-535")
        implementation = evidence["implementation"]
        artifacts = {
            "psl1ght_patch": PSL1GHT_PATCH,
            "newlib_patch": NEWLIB_PATCH,
            "openmw_patch": OPENMW_PATCH,
            "prefix_builder": BUILDER,
            "rpcs3_runner": RUNNER,
        }
        for name, path in artifacts.items():
            certificate = implementation[name]
            self.assertEqual(path.stat().st_size, certificate["bytes"])
            self.assertEqual(sha256(path), certificate["sha256"])

        self.assertIn("constructor(80)", psl1ght_patch)
        self.assertIn("constructor(81)", psl1ght_patch)
        self.assertIn("constructor(82)", newlib_patch)
        for token in ("lv2-crt0.o", "libc.a", "librt.a"):
            self.assertIn(token, openmw_patch)
        for token in (
            "expected_psl1ght_commit",
            "expected_ps3toolchain_commit",
            "expected_installed_lock_sha256",
            "--rename-section .ctors.65430=.ctors.65453",
            "expected_early_libc_sha256",
        ):
            self.assertIn(token, builder)
        for token in (
            "run-game-shell-rpcs3-wp530.ps1",
            "work_package = 'WP-535'",
            "exit $baseExitCode",
        ):
            self.assertIn(token, runner)

        order = implementation["initializer_execution_order"]
        self.assertEqual([item["priority"] for item in order], [80, 81, 82, 90])
        self.assertEqual(
            [item["symbol"] for item in order],
            ["sbrk_init", "__syscalls_init", "init_metalock", "_GLOBAL__sub_I.00090__ZSt3cin"],
        )
        self.assertTrue(evidence["deterministic_prefix"]["consecutive_builds_matched"])
        self.assertEqual(evidence["deterministic_prefix"]["archive_member_counts"], {"librt": 29, "libc": 517})

        intermediate = evidence["intermediate_v075"]["rpcs3_0042"]
        self.assertFalse(intermediate["startup_trace_observed"])
        self.assertEqual(intermediate["guest_exit_status"], 1)
        self.assertIn("CELL_ESRCH", intermediate["error"])
        stack = evidence["intermediate_v075"]["symbolized_stack"]
        self.assertEqual(stack[0], "_GLOBAL__sub_I.00090__ZSt3cin")
        self.assertEqual(stack[-1], "abort")

        final = evidence["final_v076"]
        self.assertEqual(final["debug_elf"]["sha256"], final["debug_elf"]["noop_rebuild_sha256"])
        self.assertEqual(final["debug_elf"]["bytes"], 979017880)
        self.assertEqual(final["loadable"], {"text_bytes": 53228479, "data_bytes": 2353546, "bss_bytes": 1623096})
        self.assertEqual(final["rolling_package"]["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(final["rolling_package"]["finalized_package"]["bytes"], 18337264)

        controlled = evidence["controlled_runs"]
        self.assertEqual(controlled["common"]["decoder"], "Interpreter (static)")
        self.assertFalse(controlled["common"]["loader_boundary_is_success"])
        self.assertEqual(
            controlled["common"]["startup_stage_trace"],
            ["main_entered", "game_shell_begin", "pregame_enter"],
        )
        self.assertFalse(controlled["common"]["production_marker_observed"])
        for name in ("rpcs3_0030", "rpcs3_0042"):
            run = controlled[name]
            self.assertTrue(run["application_main_observed"])
            self.assertTrue(run["game_shell_begin_observed"])
            self.assertTrue(run["pregame_enter_observed"])
            self.assertFalse(run["pregame_return_observed"])
            self.assertFalse(run["renderer_handoff_observed"])
            self.assertTrue(run["timed_out"])
            self.assertEqual(run["fatal_lines"], 0)

        for directory, hashes in evidence["runtime_evidence_sha256"].items():
            runtime_dir = RUNTIME_ROOT / directory
            for name, expected in hashes.items():
                hash_fn = sha256 if name in {"RPCS3.log", "TTY.log"} else sha256_lf
                self.assertEqual(hash_fn(runtime_dir / name), expected)

        failed_dir = RUNTIME_ROOT / evidence["intermediate_v075"]["rpcs3_0042"]["evidence_directory"].split("/")[-1]
        failed_log = (failed_dir / "RPCS3.log").read_text(encoding="utf-8")
        failed_tty = (failed_dir / "TTY.log").read_text(encoding="utf-8")
        self.assertIn("'_sys_lwmutex_lock' failed", failed_log)
        self.assertIn("CELL_ESRCH", failed_log)
        self.assertIn("Abort called.", failed_tty)

        for name in ("rpcs3_0030", "rpcs3_0042"):
            runtime_dir = RUNTIME_ROOT / controlled[name]["evidence_directory"].split("/")[-1]
            result = json.loads((runtime_dir / "result.json").read_text(encoding="utf-8"))
            trace = (runtime_dir / "guest-startup-trace.txt").read_text(encoding="utf-8")
            log = (runtime_dir / "RPCS3.log").read_text(encoding="utf-8")
            self.assertEqual(result["work_package"], "WP-535")
            self.assertTrue(result["application_main_observed"])
            self.assertEqual(result["startup_stage_trace"], "main_entered,game_shell_begin,pregame_enter")
            self.assertEqual(
                trace.splitlines(),
                [
                    "OPENMW_PS3_STARTUP_STAGE schema=1 sequence=1",
                    "OPENMW_PS3_STARTUP_STAGE schema=1 sequence=2",
                    "OPENMW_PS3_STARTUP_STAGE schema=1 sequence=3",
                ],
            )
            self.assertNotIn("Abort called.", log)

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["complete_shell_openmw_main_observed"])
        self.assertTrue(boundary["native_pregame_enter_observed"])
        for key in (
            "pregame_return_observed",
            "production_marker_observed",
            "renderer_handoff_observed",
            "live_game_shell_observed",
            "live_gameplay_observed",
            "physical_console_entry_proved",
        ):
            self.assertFalse(boundary[key])

        self.assertEqual(evidence["verification"]["renderer_evidence_tests_passed"], 110)
        self.assertIn("application-entry evidence", report)
        self.assertIn("heap 80, syscall dispatch 81, Newlib meta-lock", adr)
        self.assertIn("Do not substitute v0.74, v0.75", hardware)
        self.assertIn("WP-535's v0.76 runtime prefix", readme)


if __name__ == "__main__":
    unittest.main()
