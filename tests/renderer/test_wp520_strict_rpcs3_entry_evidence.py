from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = (
    ROOT / "reports" / "dependencies" / "wp520-strict-rpcs3-application-entry.json"
)
ADR = ROOT / "docs" / "adr" / "0058-strict-rpcs3-application-entry-gate.md"
HARDWARE = ROOT / "docs" / "wp520-hardware-game-shell-entry-check.md"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp470.ps1"
STRICT_DIR = ROOT / "reports" / "runtime" / "wp520-game-shell-static-strict"
DYNAMIC_DIR = (
    ROOT / "reports" / "runtime" / "wp520-game-shell-dynamic-no-precompile"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp520StrictRpcs3EntryEvidenceTest(unittest.TestCase):
    def test_wp520_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        strict_result = json.loads(
            (STRICT_DIR / "result.json").read_text(encoding="utf-8")
        )
        strict_log = (STRICT_DIR / "RPCS3.log").read_text(encoding="utf-8")
        dynamic_log = (DYNAMIC_DIR / "RPCS3.log").read_text(encoding="utf-8")
        dynamic_config = (DYNAMIC_DIR / "config-override.yml").read_text(
            encoding="utf-8"
        )
        runner = RUNNER.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        hardware = HARDWARE.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-520")
        contract = evidence["runner_contract"]
        # The certificate records the exact WP-520 runner revision. The live
        # runner has since gained longer observation and broader fatal parsing.
        self.assertEqual(
            contract["sha256"],
            "6b76579aba1c5bb5a88218e8e0859935dd7c3889a352bf2cab00e9e8a76b1ef4",
        )
        self.assertFalse(contract["loader_boundary_is_success_in_strict_mode"])
        for token in (
            "ContinuePastLoaderBoundary",
            "EvidenceWorkPackage",
            "ppu_decoder_requested",
            "ppu_decoder_request_honored",
            "loader_boundary_is_success",
        ):
            self.assertIn(token, runner)
        self.assertNotIn("UsePpuDynamicInterpreter", runner)

        decoder = evidence["rpcs3"]["decoder_surface"]
        self.assertEqual(
            decoder["ppu_decoders"],
            ["Interpreter (static)", "Recompiler (LLVM)"],
        )
        self.assertTrue(decoder["dynamic_interpreter_is_spu_only"])

        strict = evidence["strict_static_run"]
        self.assertEqual(strict_result["work_package"], "WP-520")
        self.assertEqual(strict_result["ppu_decoder"], "Interpreter (static)")
        self.assertEqual(
            strict_result["ppu_decoder_requested"], "Interpreter (static)"
        )
        self.assertTrue(strict_result["ppu_decoder_request_honored"])
        self.assertTrue(strict_result["continue_past_loader_boundary"])
        self.assertFalse(strict_result["loader_boundary_is_success"])
        self.assertTrue(strict_result["loader_boundary_observed"])
        self.assertFalse(strict_result["marker_observed"])
        self.assertTrue(strict_result["timed_out"])
        self.assertEqual(strict_result["fatal_lines"], 0)
        self.assertTrue(strict_result["config_unchanged"])
        self.assertEqual(strict_result["elapsed_seconds"], strict["elapsed_seconds"])
        self.assertEqual(
            strict_result["eboot_sha256"], evidence["exact_artifact"]["eboot"]["sha256"]
        )
        for token in (
            "PPU-5ab7296e5dda4a3b8aad12ef69e811b459a3ef05",
            "PPU: Reading OPD section at 0x34f7cc8",
            "_sysProcessElf",
        ):
            self.assertIn(token, strict_log)
        self.assertNotIn("OPENMW_PS3_GAME_SHELL_BEGIN", strict_log)

        strict_hashes = {
            "config_override_sha256": "config-override.yml",
            "rpcs3_log_sha256": "RPCS3.log",
            "tty_sha256": "TTY.log",
            "result_json_sha256": "result.json",
            "result_txt_sha256": "result.txt",
        }
        for key, name in strict_hashes.items():
            hash_fn = sha256_lf if name in {"result.json", "result.txt"} else sha256
            self.assertEqual(hash_fn(STRICT_DIR / name), strict["evidence"][key])

        diagnostic = evidence["invalid_dynamic_request_diagnostic"]
        self.assertEqual(diagnostic["ppu_decoder_effective"], "Recompiler (LLVM)")
        self.assertFalse(diagnostic["decoder_request_honored"])
        self.assertIn("PPU Decoder: Interpreter (dynamic)", dynamic_config)
        self.assertIn("LLVM Precompilation: false", dynamic_config)
        self.assertIn("PPU Decoder: Recompiler (LLVM)", dynamic_log)
        self.assertIn("JIT: Out of memory (size=0xd0c56, align=0x10)", dynamic_log)
        dynamic_hashes = {
            "config_override_sha256": "config-override.yml",
            "rpcs3_log_sha256": "RPCS3.log",
            "tty_sha256": "TTY.log",
        }
        for key, name in dynamic_hashes.items():
            self.assertEqual(sha256(DYNAMIC_DIR / name), diagnostic["evidence"][key])

        boundary = evidence["evidence_boundary"]
        for key in (
            "complete_shell_openmw_main_observed",
            "production_marker_observed",
            "live_game_shell_observed",
            "live_gameplay_observed",
            "physical_console_entry_proved",
            "physical_console_gameplay_proved",
        ):
            self.assertFalse(boundary[key])
        self.assertIn("Only the requested guest marker", adr)
        self.assertIn("is success.", adr)
        self.assertIn("OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1", hardware)


if __name__ == "__main__":
    unittest.main()
