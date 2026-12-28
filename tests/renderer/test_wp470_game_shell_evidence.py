from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp470-openmw-game-shell.json"
BOOTSTRAP = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
BOUNDARY = ROOT / "platform" / "ps3" / "renderer" / "LegacyGlRsxBoundary.cpp"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp470-cell-openmw-game-shell.patch"
PROBE = ROOT / "scripts" / "probe-openmw-boost-wp435.sh"
PACKAGER = ROOT / "scripts" / "package-openmw-game-shell-wp470.sh"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp470.ps1"


class GameShellEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        cls.boundary = BOUNDARY.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.probe = PROBE.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_complete_cell_game_target_linked(self) -> None:
        link = self.evidence["cell_link"]
        self.assertEqual(self.evidence["work_package"], "WP-470")
        self.assertTrue(link["executable_linked"])
        self.assertEqual(link["machine"], "PowerPC64")
        self.assertEqual(link["byte_order"], "big endian")
        self.assertEqual(link["openmw_lib"]["archive_members"], 369)
        self.assertEqual(link["components"]["archive_members"], 437)
        self.assertIn("--start-group", self.overlay)
        self.assertIn("GameShellBootstrap.cpp", self.overlay)
        self.assertIn("build_target=openmw", self.probe)

    def test_bootstrap_is_early_auditable_and_fail_closed(self) -> None:
        contract = self.evidence["game_shell_contract"]
        self.assertTrue(contract["legacy_gl_boundary_reset"])
        self.assertFalse(contract["native_rsx_sink_installed"])
        self.assertEqual(
            contract["guest_marker_path"],
            "/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt",
        )
        self.assertIn("OPENMW_PS3_GAME_SHELL_BEGIN", self.bootstrap)
        self.assertIn("openmw_ps3_wp470_entry.txt", self.bootstrap)
        self.assertIn("native_draw_packet_required", self.boundary)
        self.assertIn("GL_INVALID_OPERATION", self.boundary)

    def test_cell_toc_policy_is_reproducible(self) -> None:
        adaptations = self.evidence["link_adaptations"]
        self.assertIn("FFmpeg PPU C", adaptations["minimal_toc"])
        self.assertIn("ICU PPU C++", adaptations["minimal_toc"])
        self.assertIn("-mminimal-toc", self.overlay)
        for script in (
            "test-ffmpeg-wp410.sh",
            "test-icu-wp405.sh",
            "test-openal-wp445.sh",
        ):
            text = (ROOT / "scripts" / script).read_text(encoding="utf-8")
            self.assertIn("-mminimal-toc", text)

    def test_two_file_rolling_package_is_bounded(self) -> None:
        baseline = self.evidence["rolling_baseline"]
        self.assertEqual(
            baseline["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"]
        )
        self.assertEqual(baseline["eboot"]["bytes"], 19915136)
        self.assertIn("expected=$'PARAM.SFO\\nUSRDIR/EBOOT.BIN'", self.packager)
        self.assertIn("make_self_npdrm", self.packager)
        self.assertIn("package_finalize", self.packager)

    def test_rpc3_result_is_not_overclaimed(self) -> None:
        runtime = self.evidence["rpcs3_runtime"]
        boundary = self.evidence["runtime_boundary"]
        self.assertTrue(runtime["final_eboot_accepted"])
        self.assertFalse(runtime["final_eboot_marker_observed"])
        self.assertEqual(runtime["fatal_lines"], 0)
        self.assertTrue(runtime["config_unchanged"])
        self.assertIn("_sysProcessElf", runtime["repeatable_loader_boundary"])
        self.assertFalse(boundary["openmw_main_evidenced"])
        self.assertFalse(boundary["live_mygui_batch_executed_in_game_shell"])
        self.assertIn("guest-entry-marker.txt", self.runner)
        self.assertIn("config_unchanged", self.runner)
        self.assertIn("[ValidateRange(0, 300)]", self.runner)
        self.assertIn("Thread terminated due to fatal error", self.runner)
        self.assertIn("PPU Trap!", self.runner)
        self.assertIn("CELL_ENOMEM", self.runner)
        self.assertIn("terminate called after throwing", self.runner)
        self.assertIn("[switch] $UseBasicKeyboard", self.runner)
        self.assertIn("$match.Groups[1].Value + 'Basic'", self.runner)
        self.assertIn("keyboard_handler_request_honored", self.runner)


if __name__ == "__main__":
    unittest.main()
