from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp897-stock-tes3mp-remote-actor-lifecycle.json"


def normalized_bytes(path: Path) -> bytes:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode()


def result_fields(path: Path) -> dict[str, str]:
    return dict(
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if "=" in line
    )


class Wp897RemoteLifecycleEvidenceTest(unittest.TestCase):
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
            self.assertEqual(
                hashlib.sha256(content).hexdigest(), self.run_report[hash_key]
            )

    def test_scene_update_render_and_disconnect_markers_are_exact(self) -> None:
        marker_hashes = {
            "guest-remote-actor-scene.txt": "scene_marker_lf_sha256",
            "guest-remote-actor-render.txt": "initial_render_marker_lf_sha256",
            "guest-remote-actor-update.txt": "update_marker_lf_sha256",
            "guest-remote-actor-update-render.txt": "updated_render_marker_lf_sha256",
            "guest-remote-actor-disconnect.txt": "disconnect_marker_lf_sha256",
        }
        for filename, hash_key in marker_hashes.items():
            self.assertEqual(
                hashlib.sha256(normalized_bytes(self.evidence / filename)).hexdigest(),
                self.run_report[hash_key],
            )

    def test_remote_actor_lifecycle_is_joined_by_guest_actor_guid(self) -> None:
        peer = self.report["stock_peer"]
        self.assertNotEqual(peer["rpcs3_player_guid"], peer["guest_remote_actor_guid"])
        update = self.run_report["remote_actor_update"]
        self.assertEqual(update["target_y"], update["applied_y"])
        self.assertEqual(update["health_expected"], update["health_applied"])
        self.assertGreater(update["interpolated_frames"], 0)
        self.assertGreater(update["stats_updates"], 0)
        render = self.run_report["remote_actor_updated_native_submission"]
        self.assertGreater(render["draws_visited"], 0)
        self.assertGreater(render["draws_submitted"], 0)
        disconnect = self.run_report["remote_actor_disconnect"]
        self.assertEqual(disconnect["actor_deletes"], 1)
        self.assertEqual(disconnect["references_after_disconnect"], 0)
        self.assertEqual(disconnect["tracked_players_after_disconnect"], 0)
        for field in (
            "remote_actor_update_marker_passed",
            "remote_actor_update_tty_passed",
            "remote_actor_updated_render_marker_passed",
            "remote_actor_updated_render_tty_passed",
            "remote_actor_disconnect_marker_passed",
            "remote_actor_disconnect_tty_passed",
            "wp897_gate_passed",
            "passed",
        ):
            self.assertEqual(self.fields[field], "True")

    def test_inherited_owner_world_gate_passes_without_pixel_actor_claim(self) -> None:
        self.assertTrue(self.run_report["all_goty_masters_loaded"])
        self.assertTrue(self.run_report["cell_activation_observed"])
        self.assertEqual(self.run_report["world_draws"], 15)
        self.assertEqual(self.run_report["presentation_stages"], [1, 2, 3, 4])
        framebuffer = self.run_report["framebuffer"]
        self.assertTrue(framebuffer["independent_verifier_passed"])
        self.assertTrue(framebuffer["capture_precedes_delayed_peer"])
        self.assertFalse(framebuffer["pixel_isolated_remote_actor_claimed"])

    def test_physical_boundaries_remain_open(self) -> None:
        gates = self.report["explicit_gates"]
        self.assertEqual(
            gates["tes3mp_start_to_visible_world"][
                "rpcs3_pixel_isolated_remote_actor_visibility"
            ],
            "open",
        )
        self.assertEqual(gates["single_player_start_to_visible_world"]["physical_ps3"], "open")
        self.assertEqual(gates["tes3mp_start_to_visible_world"]["physical_ps3"], "open")
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp897_package_created"])
        self.assertFalse(hardware["hardware_test_requested"])
        self.assertFalse(hardware["physical_in_game_geometry_observed"])
        self.assertEqual(hardware["active_hardware_target"]["label"], "WP-891 v1.71")
        self.assertEqual(
            hardware["active_hardware_target"]["sha256"],
            "8f98a0402576ee7ea73ba93d25340f188679133923fdfc70d6b1970eb453a600",
        )


if __name__ == "__main__":
    unittest.main()
