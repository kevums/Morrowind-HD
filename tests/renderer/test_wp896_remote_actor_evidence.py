from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp896-stock-tes3mp-remote-actor-native-rsx.json"


def normalized_bytes(path: Path) -> bytes:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode()


def result_fields(path: Path) -> dict[str, str]:
    return dict(
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if "=" in line
    )


class Wp896RemoteActorEvidenceTest(unittest.TestCase):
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

    def test_stock_peer_mirrored_the_live_owner_cell(self) -> None:
        peer = self.report["stock_peer"]
        self.assertTrue(peer["passed"])
        self.assertEqual(peer["mirrored_cell"], "Unknown Shipwreck, Cabin")
        self.assertGreater(peer["position_sends"], 0)
        self.assertGreater(peer["cell_sends"], 0)
        self.assertGreater(peer["cell_state_sends"], 0)
        self.assertEqual(peer["malformed_packets"], 0)
        self.assertEqual(peer["connection_losses"], 0)
        self.assertEqual(self.fields["stock_world_anchor_ready"], "True")
        self.assertEqual(self.fields["stock_world_anchor_ended_cleanly"], "True")

    def test_scene_and_native_submission_are_both_attributed(self) -> None:
        scene = self.run_report["remote_actor_scene"]
        render = self.run_report["remote_actor_native_submission"]
        self.assertEqual(scene["actor_creates"], 1)
        self.assertEqual(scene["engine_references"], 1)
        self.assertTrue(scene["scene_node_present"])
        self.assertGreater(render["draws_visited"], 0)
        self.assertGreater(render["draws_submitted"], 0)
        self.assertLessEqual(render["draws_submitted"], render["draws_visited"])
        self.assertEqual(self.fields["remote_actor_scene_marker_passed"], "True")
        self.assertEqual(self.fields["remote_actor_scene_tty_passed"], "True")
        self.assertEqual(self.fields["remote_actor_render_marker_passed"], "True")
        self.assertEqual(self.fields["remote_actor_render_tty_passed"], "True")
        self.assertEqual(self.fields["wp896_gate_passed"], "True")
        self.assertEqual(self.fields["passed"], "True")

    def test_inherited_owner_world_and_framebuffer_gates_remain_closed(self) -> None:
        self.assertTrue(self.run_report["all_goty_masters_loaded"])
        self.assertTrue(self.run_report["cell_activation_observed"])
        self.assertEqual(self.run_report["world_draws"], 15)
        self.assertEqual(self.run_report["presentation_stages"], [1, 2, 3, 4])
        framebuffer = self.run_report["framebuffer"]
        self.assertTrue(framebuffer["independent_verifier_passed"])
        self.assertEqual((framebuffer["width"], framebuffer["height"]), (1280, 720))
        self.assertGreater(framebuffer["world_region_nonblack_pixels"], 0)
        self.assertEqual(self.run_report["fatal_lines"], 0)

    def test_physical_and_pixel_visibility_boundaries_remain_open(self) -> None:
        framebuffer = self.run_report["framebuffer"]
        self.assertTrue(framebuffer["capture_precedes_delayed_peer"])
        self.assertFalse(framebuffer["pixel_isolated_remote_actor_claimed"])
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
        self.assertFalse(hardware["wp896_package_created"])
        self.assertFalse(hardware["hardware_test_requested"])
        self.assertFalse(hardware["physical_in_game_geometry_observed"])
        self.assertEqual(hardware["active_hardware_target"]["label"], "WP-891 v1.71")
        self.assertEqual(
            hardware["active_hardware_target"]["sha256"],
            "8f98a0402576ee7ea73ba93d25340f188679133923fdfc70d6b1970eb453a600",
        )


if __name__ == "__main__":
    unittest.main()
