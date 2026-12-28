from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp895-owned-goty-paired-session-visible-world.json"


def normalized_bytes(path: Path) -> bytes:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode("utf-8")


def result_fields(path: Path) -> dict[str, str]:
    return dict(
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if "=" in line
    )


class Wp895OwnedGotyPairedSessionEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_one_eboot_and_owner_content_boundary(self) -> None:
        build = self.report["build"]["shared_eboot"]
        self.assertTrue(build["same_in_both_modes"])
        self.assertEqual(
            build["sha256"],
            "3346f256bdb80fba3cf4f63a781e58c6ecfa0d18558c13e3fc41cebbe69a35ec",
        )
        owner = self.report["staging"]["owner_content"]
        self.assertTrue(owner["linked_not_copied"])
        self.assertTrue(owner["excluded_from_payload_manifests"])
        self.assertFalse(owner["source_paths_included"])
        self.assertFalse(owner["distributable"])
        self.assertEqual(
            owner["tree_sha256"],
            "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a",
        )
        self.assertEqual(
            self.report["staging"]["only_free_stage_difference"],
            "USRDIR/openmw/wp894-single-player.enabled",
        )

    def test_both_owner_goty_modes_close_the_rpcs3_world_gate(self) -> None:
        for mode, expected_session in (("single_player", "0"), ("tes3mp", "1")):
            run = self.report["rpcs3"][mode]
            evidence = ROOT / run["evidence"]
            tty_bytes = normalized_bytes(evidence / "TTY.log")
            result_bytes = normalized_bytes(evidence / "result.txt")
            self.assertEqual(
                (len(tty_bytes), hashlib.sha256(tty_bytes).hexdigest()),
                (run["tty_lf_bytes"], run["tty_lf_sha256"]),
            )
            self.assertEqual(
                (len(result_bytes), hashlib.sha256(result_bytes).hexdigest()),
                (run["result_lf_bytes"], run["result_lf_sha256"]),
            )
            fields = result_fields(evidence / "result.txt")
            self.assertEqual(fields["session_mode"], expected_session)
            for key in (
                "session_ready",
                "renderer_handoff_ready",
                "cell_activation_observed",
                "native_world_active_observed",
                "native_world_presented",
                "native_world_readback_passed",
                "owned_goty_all_masters_loaded",
                "owned_goty_visible_world_gate_passed",
                "wp895_gate_passed",
                "passed",
            ):
                self.assertEqual(fields[key], "True", key)
            self.assertEqual(fields["native_world_present_stage_sequence"], "1,2,3,4")
            self.assertEqual(fields["native_world_present_world_draws"], "15")
            self.assertEqual(fields["native_world_readback_width"], "1280")
            self.assertEqual(fields["native_world_readback_height"], "720")
            self.assertEqual(fields["fatal_lines"], "0")

    def test_session_specific_layer_behavior_is_independently_required(self) -> None:
        single = self.report["rpcs3"]["single_player"]
        tes3mp = self.report["rpcs3"]["tes3mp"]
        self.assertFalse(single["tes3mp_selected"])
        self.assertFalse(single["tes3mp_config_or_packets_observed"])
        self.assertTrue(tes3mp["stock_server_startup_response"])
        single_fields = result_fields(ROOT / single["evidence"] / "result.txt")
        tes3mp_fields = result_fields(ROOT / tes3mp["evidence"] / "result.txt")
        self.assertEqual(single_fields["single_player_skipped_network"], "True")
        self.assertEqual(tes3mp_fields["tes3mp_selected"], "True")

    def test_independent_framebuffer_evidence_matches_across_modes(self) -> None:
        single = self.report["rpcs3"]["single_player"]["framebuffer"]
        tes3mp = self.report["rpcs3"]["tes3mp"]["framebuffer"]
        self.assertTrue(single["independent_verifier_passed"])
        self.assertEqual(single, tes3mp)
        self.assertGreater(single["different_pixels"], 0)
        self.assertGreater(single["world_region_nonblack_pixels"], 0)
        self.assertGreater(single["depth_different_pixels"], 0)

    def test_audit_and_physical_boundaries_remain_explicit(self) -> None:
        progress = self.report["audit_progress"]
        self.assertTrue(progress["vanilla_plus_external_sources_missing"])
        self.assertTrue(progress["cecha_b_deferred_until_ordinary_ps3_paths"])
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp895_package_created"])
        self.assertFalse(hardware["hardware_test_requested"])
        self.assertFalse(hardware["physical_in_game_geometry_observed"])
        self.assertFalse(hardware["single_player_working_on_hardware_claimed"])
        self.assertFalse(hardware["tes3mp_working_on_hardware_claimed"])
        target = hardware["active_hardware_target"]
        self.assertEqual(target["label"], "WP-891 v1.71")
        self.assertEqual(
            target["sha256"],
            "8f98a0402576ee7ea73ba93d25340f188679133923fdfc70d6b1970eb453a600",
        )
        self.assertEqual(target["physical_result"], "pending")
        gates = self.report["explicit_gates"]
        self.assertEqual(gates["single_player_start_to_visible_world"]["physical_ps3"], "open")
        self.assertEqual(gates["tes3mp_start_to_visible_world"]["physical_ps3"], "open")


if __name__ == "__main__":
    unittest.main()
