from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp894-paired-session-visible-world.json"


def normalized_bytes(path: Path) -> bytes:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode("utf-8")


def result_fields(path: Path) -> dict[str, str]:
    return dict(
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if "=" in line
    )


class Wp894PairedSessionVisibleWorldEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_audit_progresses_ordinary_ps3_paths_only(self) -> None:
        progress = self.report["audit_progress"]
        self.assertEqual(
            progress["wp893_delta"]["REQ-STEREO-FRAMESEQUENTIAL"],
            "not_implemented_to_partial",
        )
        self.assertEqual(
            progress["wp893_delta"]["REQ-STEREO-SBS"],
            "not_implemented_to_partial",
        )
        summary = progress["wp893_delta"]["derived_summary_after_wp893"]
        self.assertEqual(sum(summary[key] for key in (
            "verified", "partial", "external_sources_missing", "not_implemented"
        )), 25)
        self.assertTrue(progress["cecha_b_deferred_until_ordinary_ps3_paths"])

    def test_one_eboot_and_one_payload_serve_both_modes(self) -> None:
        build = self.report["build"]["shared_eboot"]
        self.assertTrue(build["same_in_both_modes"])
        self.assertEqual(
            build["sha256"],
            "3346f256bdb80fba3cf4f63a781e58c6ecfa0d18558c13e3fc41cebbe69a35ec",
        )
        staging = self.report["staging"]
        self.assertTrue(staging["generated_content_only"])
        self.assertFalse(staging["bethesda_or_third_party_content"])
        self.assertEqual(
            staging["only_stage_difference"],
            "USRDIR/openmw/wp894-single-player.enabled",
        )

    def test_both_rpcs3_modes_close_the_shared_visible_world_gate(self) -> None:
        for mode, expected_session in (("single_player", "0"), ("tes3mp", "1")):
            run = self.report["rpcs3"][mode]
            evidence = ROOT / run["evidence"]
            tty = evidence / "TTY.log"
            result = evidence / "result.txt"
            tty_bytes = normalized_bytes(tty)
            result_bytes = normalized_bytes(result)
            self.assertEqual((len(tty_bytes), hashlib.sha256(tty_bytes).hexdigest()), (
                run["tty_lf_bytes"], run["tty_lf_sha256"]
            ))
            self.assertEqual((len(result_bytes), hashlib.sha256(result_bytes).hexdigest()), (
                run["result_lf_bytes"], run["result_lf_sha256"]
            ))
            fields = result_fields(result)
            self.assertEqual(fields["session_mode"], expected_session)
            for key in (
                "session_ready",
                "renderer_handoff_ready",
                "cell_activation_observed",
                "native_world_active_observed",
                "native_world_presented",
                "wp894_gate_passed",
                "passed",
            ):
                self.assertEqual(fields[key], "True", key)
            self.assertEqual(fields["native_world_present_stage_sequence"], "1,2,3,4")
            self.assertEqual(fields["native_world_present_world_draws"], "1")
            self.assertEqual(fields["native_world_present_geometry_uploads"], "116")
            self.assertEqual(fields["fatal_lines"], "0")

    def test_session_layers_are_independently_required(self) -> None:
        single = self.report["rpcs3"]["single_player"]
        tes3mp = self.report["rpcs3"]["tes3mp"]
        self.assertFalse(single["tes3mp_selected"])
        self.assertFalse(single["tes3mp_config_or_packets_observed"])
        self.assertTrue(tes3mp["stock_server_startup_response"])
        gates = self.report["explicit_gates"]
        self.assertEqual(
            gates["single_player_start_to_visible_world"]["physical_ps3"], "open"
        )
        self.assertEqual(
            gates["tes3mp_start_to_visible_world"]["physical_ps3"], "open"
        )

    def test_physical_boundary_and_frozen_target_remain_exact(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp894_package_created"])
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


if __name__ == "__main__":
    unittest.main()
