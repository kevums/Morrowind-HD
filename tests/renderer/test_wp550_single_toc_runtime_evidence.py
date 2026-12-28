from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp550-single-toc-runtime-bootstrap.json"
REPORT = ROOT / "reports" / "dependencies" / "wp550-single-toc-runtime-bootstrap.md"
ADR = ROOT / "docs" / "adr" / "0064-single-toc-and-free-runtime-bootstrap.md"
README = ROOT / "README.md"
RUNTIME = ROOT / "reports" / "runtime" / "wp550-runtime-bootstrap-rpcs3-0042-static"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp550SingleTocRuntimeEvidenceTest(unittest.TestCase):
    def test_wp550_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        self.assertEqual(evidence["work_package"], "WP-550")

        for certificate in evidence["implementation"].values():
            path = ROOT / certificate["path"]
            self.assertEqual(path.stat().st_size, certificate["bytes"])
            self.assertEqual(sha256(path), certificate["sha256"])

        path_overlay = (ROOT / evidence["implementation"]["runtime_path_overlay"]["path"]).read_text(
            encoding="utf-8"
        )
        temp_overlay = (ROOT / evidence["implementation"]["temp_path_overlay"]["path"]).read_text(
            encoding="utf-8"
        )
        self.assertIn('return "/app_home"', path_overlay)
        self.assertIn('GLOBAL_CONFIG_PATH "/app_home"', path_overlay)
        self.assertIn('SYSCONFDIR "/app_home/openmw"', path_overlay)
        self.assertIn("FORCE)", path_overlay)
        self.assertIn('path("/dev_hdd0/tmp")', temp_overlay)

        toc_tool = (ROOT / "tools" / "audit_ppu_archive_toc.py").read_text(encoding="utf-8")
        verifier = (ROOT / "scripts" / "verify-openmw-runtime-wp550.sh").read_text(
            encoding="utf-8"
        )
        packager = (ROOT / "scripts" / "package-openmw-runtime-wp550.sh").read_text(
            encoding="utf-8"
        )
        runner = (ROOT / "scripts" / "run-game-shell-rpcs3-wp550.ps1").read_text(
            encoding="utf-8"
        )
        ffmpeg_builder = (ROOT / "scripts" / "test-ffmpeg-wp410.sh").read_text(
            encoding="utf-8"
        )
        sqlite_builder = (ROOT / "scripts" / "test-sqlite-wp455.sh").read_text(
            encoding="utf-8"
        )
        self.assertIn("--max-toc-bytes", toc_tool)
        self.assertIn("--no-multi-toc", verifier)
        self.assertIn("65536", verifier)
        self.assertIn("PAYLOAD-SHA256SUMS", packager)
        self.assertIn("contains prohibited game/mod content", packager)
        self.assertIn("runtime_bootstrap_gate_passed", runner)
        self.assertIn("engine_running_observed", runner)
        self.assertIn("clean_content_boundary_observed", runner)
        self.assertIn("-mminimal-toc", ffmpeg_builder)
        self.assertIn("-mminimal-toc", sqlite_builder)
        self.assertIn("audit_ppu_archive_toc.py", ffmpeg_builder)
        self.assertIn("audit_ppu_archive_toc.py", sqlite_builder)

        archives = evidence["minimal_toc_archives"]
        self.assertEqual(archives["max_global_toc_section_bytes"], 8)
        self.assertEqual(archives["sqlite"]["toc_total_bytes"], 8)
        self.assertLessEqual(archives["libpng"]["toc_total_bytes"], 14 * 8)
        for archive in archives["ffmpeg"]["archives"].values():
            self.assertLessEqual(archive["toc_total_bytes"], archive["toc_sections"] * 8)

        link = evidence["link"]
        diagnostic = link["diagnostic_debug_elf"]
        self.assertEqual(diagnostic["sha256"], diagnostic["noop_rebuild_sha256"])
        self.assertEqual(diagnostic["got_bytes"], 51504)
        self.assertEqual(diagnostic["single_toc_margin_bytes"], 65536 - 51504)
        self.assertFalse(link["production_debug_elf"]["pregame_automation"])

        package = evidence["diagnostic_v082"]["rolling_package"]
        self.assertEqual(package["runtime_files"], 351)
        self.assertEqual(package["resource_files"], 349)
        self.assertEqual(package["payload_files"], 353)
        self.assertFalse(package["contains_proprietary_content"])

        result = json.loads((RUNTIME / "result.json").read_text(encoding="utf-8"))
        tty = (RUNTIME / "TTY.log").read_text(encoding="utf-8")
        log = (RUNTIME / "RPCS3.log").read_text(encoding="utf-8")
        self.assertTrue(result["complete_game_shell_observed"])
        self.assertTrue(result["abi_stability_observed"])
        self.assertTrue(result["runtime_files_observed"])
        self.assertTrue(result["content_required_boundary_observed"])
        self.assertTrue(result["clean_content_boundary_observed"])
        self.assertTrue(result["runtime_bootstrap_gate_passed"])
        self.assertFalse(result["engine_running_observed"])
        self.assertFalse(result["post_shell_stability_observed"])
        self.assertFalse(result["strict_shell_gate_passed"])
        self.assertFalse(result["emulator_fault_observed"])
        self.assertEqual(result["guest_exit_status"], 0)
        self.assertIn("Loading config file: /app_home/openmw/openmw.cfg", tty)
        self.assertIn("Loading settings file: /app_home/openmw/defaults.bin", tty)
        self.assertIn("No content file given", tty)
        self.assertIn("/app_home/openmw/resources/version", log)
        self.assertNotIn("Access violation", log)
        self.assertNotIn("CELL_ENOMEM", log)

        for name, expected in evidence["runtime_evidence_sha256"].items():
            hash_fn = sha256 if name in {"RPCS3.log", "TTY.log"} else sha256_lf
            self.assertEqual(hash_fn(RUNTIME / name), expected)

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["single_ppu_toc_linked"])
        self.assertTrue(boundary["free_runtime_payload_loaded"])
        self.assertFalse(boundary["owned_content_loaded"])
        self.assertFalse(boundary["live_gameplay_observed"])
        self.assertIn("not a playable release", ADR.read_text(encoding="utf-8"))
        self.assertIn("Owned-content loading", REPORT.read_text(encoding="utf-8"))
        self.assertIn("WP-550", README.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
