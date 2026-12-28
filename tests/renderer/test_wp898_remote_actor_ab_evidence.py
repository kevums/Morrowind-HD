from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp898-stock-tes3mp-remote-actor-framebuffer-ab.json"


def normalized_bytes(path: Path) -> bytes:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode()


def result_fields(path: Path) -> dict[str, str]:
    return dict(
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if "=" in line
    )


class Wp898RemoteActorAbEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.run_report = cls.report["rpcs3"]
        cls.evidence = ROOT / cls.run_report["evidence"]
        cls.fields = result_fields(cls.evidence / "result.txt")

    def test_accepted_transcript_hashes_are_exact(self) -> None:
        for filename, byte_key, hash_key in (
            ("TTY.log", "tty_lf_bytes", "tty_lf_sha256"),
            ("result.txt", "result_lf_bytes", "result_lf_sha256"),
            ("stock-world-anchor.log", "anchor_lf_bytes", "anchor_lf_sha256"),
        ):
            content = normalized_bytes(self.evidence / filename)
            self.assertEqual(len(content), self.run_report[byte_key])
            self.assertEqual(hashlib.sha256(content).hexdigest(), self.run_report[hash_key])

    def test_lifecycle_and_ab_markers_are_exact(self) -> None:
        marker_hashes = {
            "guest-remote-actor-scene.txt": "scene_marker_lf_sha256",
            "guest-remote-actor-render.txt": "initial_render_marker_lf_sha256",
            "guest-remote-actor-update.txt": "update_marker_lf_sha256",
            "guest-remote-actor-update-render.txt": "updated_render_marker_lf_sha256",
            "guest-remote-actor-suppressed-render.txt": "suppressed_render_marker_lf_sha256",
            "guest-remote-actor-disconnect.txt": "disconnect_marker_lf_sha256",
            "guest-remote-actor-present.txt": "present_marker_lf_sha256",
            "guest-remote-actor-absent.txt": "absent_marker_lf_sha256",
            "guest-remote-actor-ab.txt": "ab_result_marker_lf_sha256",
            "remote-actor-ab-verification.json": "verification_lf_sha256",
        }
        for filename, hash_key in marker_hashes.items():
            self.assertEqual(
                hashlib.sha256(normalized_bytes(self.evidence / filename)).hexdigest(),
                self.run_report[hash_key],
            )

    def test_adjacent_frame_control_and_pixels_pass(self) -> None:
        submission = self.run_report["diagnostic_native_submission"]
        self.assertEqual(submission["draws_submitted"], 21)
        self.assertEqual(submission["diagnostic_draws"], 21)
        self.assertEqual(submission["diagnostic_texture_uploads"], 1)
        self.assertTrue(submission["projection_stable"])
        self.assertNotEqual(
            submission["present_full_matrix_hash"],
            submission["suppressed_full_matrix_hash"],
        )
        framebuffer = self.run_report["framebuffer_ab"]
        self.assertEqual(framebuffer["differing_pixels"], 2641)
        self.assertTrue(framebuffer["bounded_difference"])
        self.assertTrue(framebuffer["spatially_localized"])
        self.assertTrue(framebuffer["independent_verifier_passed"])
        for filename, hash_key in (
            ("guest-remote-actor-present.ppm", "present_sha256"),
            ("guest-remote-actor-absent.ppm", "absent_sha256"),
        ):
            payload = (self.evidence / filename).read_bytes()
            self.assertEqual(len(payload), framebuffer["bytes_each"])
            self.assertEqual(hashlib.sha256(payload).hexdigest(), framebuffer[hash_key])
        for field in (
            "remote_actor_ab_projection_stable",
            "remote_actor_ab_diagnostic_highlight_passed",
            "remote_actor_ab_readbacks_passed",
            "remote_actor_ab_pixels_passed",
            "wp898_gate_passed",
            "passed",
        ):
            self.assertEqual(self.fields[field], "True")

    def test_diagnostic_result_does_not_promote_ordinary_visibility(self) -> None:
        material = self.report["diagnostic_material"]
        self.assertTrue(material["real_geometry_preserved"])
        self.assertTrue(material["source_texture_overridden"])
        self.assertFalse(material["ordinary_world_lit_visibility_claimed"])
        framebuffer = self.run_report["framebuffer_ab"]
        self.assertTrue(framebuffer["diagnostic_geometry_pixels_claimed"])
        self.assertFalse(framebuffer["ordinary_textured_actor_visibility_claimed"])
        self.assertFalse(framebuffer["ordinary_textured_world_visibility_claimed"])
        gates = self.report["explicit_gates"]
        self.assertEqual(
            gates["single_player_start_to_visible_world"]["rpcs3_ordinary_textured_world_visibility"],
            "open",
        )
        self.assertEqual(
            gates["tes3mp_start_to_visible_world"]["rpcs3_ordinary_textured_remote_actor_visibility"],
            "open",
        )

    def test_physical_boundaries_and_frozen_target_remain_open(self) -> None:
        gates = self.report["explicit_gates"]
        self.assertEqual(gates["single_player_start_to_visible_world"]["physical_ps3"], "open")
        self.assertEqual(gates["tes3mp_start_to_visible_world"]["physical_ps3"], "open")
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp898_package_created"])
        self.assertFalse(hardware["hardware_test_requested"])
        self.assertFalse(hardware["physical_in_game_geometry_observed"])
        self.assertFalse(hardware["single_player_working_on_hardware_claimed"])
        self.assertFalse(hardware["tes3mp_working_on_hardware_claimed"])
        self.assertEqual(hardware["active_hardware_target"]["label"], "WP-891 v1.71")
        self.assertEqual(
            hardware["active_hardware_target"]["sha256"],
            "8f98a0402576ee7ea73ba93d25340f188679133923fdfc70d6b1970eb453a600",
        )


if __name__ == "__main__":
    unittest.main()
