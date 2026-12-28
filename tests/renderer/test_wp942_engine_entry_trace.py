from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp625_handoff_trace import analyze as analyze_handoff
from tools.analyze_wp936_rsx_init_trace import analyze as analyze_rsx
from tools.analyze_wp940_video_confirmation_trace import analyze as analyze_confirmation
from tools.analyze_wp942_engine_trace import analyze as analyze_engine


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "reports/runtime/wp941-hardware-xmb-0001"


class Wp942EngineEntryTraceTest(unittest.TestCase):
    def test_wp941_capture_is_archived_byte_exact(self) -> None:
        expected = {
            "openmw_ps3_wp470_entry.txt": "c01702ffbd28630563504ecf2851c1a36eda8fbc0aec9429beefffc30250143b",
            "openmw_ps3_wp475_rsx_sink.txt": "ad6c3ec3df12d1e051b59d4a318e179aeacdd0e158959be1348f4fd005c8a45d",
            "openmw_ps3_wp480_frame_lifecycle.txt": "38ab0648f3d59e2b871a78432d3ac00d2603ae7a73c9e2d7a53a8291c5cd94e8",
            "openmw_ps3_wp495_pregame_handoff.txt": "f52e5d3db4c235575814837a8e0a329da733365c65a8e5b8d9684f33a46789ab",
            "openmw_ps3_wp530_startup_trace.txt": "85ff63148f4972d3737f23a34ded74189c5a9c20276a02d5817234900ff1ab08",
            "openmw_ps3_wp625_handoff_trace.txt": "6d8557cce6ea31eab2a07b16d517125b1245359a0b0e0b978ef697a9d3d84962",
            "openmw_ps3_wp936_rsx_init_trace.txt": "d7ab2dc4428b17430f5d08f382b37c017486712c6327a416beb26732b91a44a9",
            "openmw_ps3_wp938_video_transition_trace.txt": "46ed2e1b1c9c9fbeff365b2f1285a11d6f5e8d35b12323e4ad10c9be9284720f",
            "openmw_ps3_wp940_video_confirmation_trace.txt": "fc2b23daa34675cd4ef50bffb14ec63be4abd6a7422ba1966df11c3ea5faaa04",
        }
        for name, digest in expected.items():
            self.assertEqual(
                hashlib.sha256((CAPTURE / name).read_bytes()).hexdigest(), digest
            )

    def test_wp941_completed_shared_renderer_handoff(self) -> None:
        handoff = analyze_handoff(CAPTURE / "openmw_ps3_wp625_handoff_trace.txt")
        self.assertEqual(handoff["attempt_count"], 6)
        self.assertEqual(handoff["selected_attempt"], 6)
        self.assertEqual(handoff["classification"], "handoff_completed_begin_returned_true")
        selected = handoff["attempts"][5]
        self.assertTrue(selected["handoff_succeeded"])
        self.assertTrue(selected["begin_returned"])
        rsx = analyze_rsx(CAPTURE / "openmw_ps3_wp936_rsx_init_trace.txt")
        self.assertEqual(rsx["classification"], "rsx_initialization_completed")
        confirmation = analyze_confirmation(
            CAPTURE / "openmw_ps3_wp940_video_confirmation_trace.txt"
        )
        self.assertEqual(
            confirmation["classification"], "confirmation_advisory_accepted"
        )

    def test_engine_trace_decoder_localizes_wrap_and_engine_go(self) -> None:
        cases = {
            "OPENMW_PS3_ENGINE_STAGE schema=1 sequence=1 value=1\nOPENMW_PS3_ENGINE_STAGE schema=1 sequence=2 value=0\n": (
                "wrap_application_not_entered",
                "wrap_begin",
            ),
            "".join(
                f"OPENMW_PS3_ENGINE_STAGE schema=1 sequence={sequence} value=1\n"
                for sequence in range(1, 10)
            ): ("run_application_reached", "parse_options_begin"),
            "".join(
                f"OPENMW_PS3_ENGINE_STAGE schema=1 sequence={sequence} value=1\n"
                for sequence in range(1, 14)
            ): ("engine_go_reached", "engine_go_begin"),
        }
        with tempfile.TemporaryDirectory() as temporary:
            for index, (text, expected) in enumerate(cases.items()):
                trace = Path(temporary) / f"trace-{index}.txt"
                trace.write_text(text, encoding="utf-8", newline="\n")
                result = analyze_engine(trace)
                self.assertEqual(result["classification"], expected[0])
                self.assertEqual(result["last_stage"]["stage"], expected[1])

    def test_engine_trace_allows_control_flow_to_skip_optional_stages(self) -> None:
        text = "".join(
            f"OPENMW_PS3_ENGINE_STAGE schema=1 sequence={sequence} value=1\n"
            for sequence in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 16)
        )
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "trace.txt"
            trace.write_text(text, encoding="utf-8", newline="\n")
            result = analyze_engine(trace)
            self.assertTrue(result["parser"]["valid"])
            self.assertEqual(result["classification"], "run_application_reached")
            self.assertEqual(result["last_stage"]["stage"], "wrap_return")

    def test_overlay_instruments_every_engine_boundary(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp942-ps3-engine-entry-trace.patch"
        ).read_text(encoding="utf-8")
        header = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.hpp"
        ).read_text(encoding="utf-8")
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        for stage in (
            "HandoffReturned",
            "WrapBegin",
            "ApplicationEntered",
            "PlatformInitComplete",
            "OsgNotifyComplete",
            "ConfigurationManagerComplete",
            "EngineConstructComplete",
            "ParseOptionsBegin",
            "PluginCheckComplete",
            "EngineGoBegin",
            "ApplicationReturn",
            "WrapReturn",
        ):
            self.assertIn(stage, header)
            self.assertIn(stage, overlay)
        self.assertIn("openmw_ps3_wp942_engine_trace.txt", source)

    def test_wp942_rpcs3_gate_and_wp943_package_are_exact(self) -> None:
        evidence = ROOT / "reports/runtime/wp942-owned-goty-engine-entry-trace-rpcs3-0001"
        result = json.loads((evidence / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(result["wp942_gate_passed"])
        self.assertTrue(result["engine_go_begin_reached"])
        self.assertEqual(result["engine_last_stage_sequence"], 13)
        self.assertEqual(result["native_world_readback_nonblack_pixels"], 8734)
        engine = analyze_engine(evidence / "openmw_ps3_wp942_engine_trace.txt")
        self.assertEqual(engine["classification"], "engine_go_reached")
        self.assertEqual(
            engine["source"]["sha256"],
            "d8dc6975b3ca43b77c4099b9dcecdd3158bf825203c7ec183c60fbf03f3c0746",
        )

        package = ROOT / (
            "artifacts/updates/wp943-v1.77-single-player-engine-entry-trace/"
            "openmw-ps3-wp943-v1.77-single-player-engine-entry-trace-update.gnpdrm.pkg"
        )
        self.assertEqual(package.stat().st_size, 26611376)
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            "483b2afccf514071aabe842e5b7fa712540e23b6ef54639f4f12f761d753267d",
        )

    def test_wp943_sources_preserve_single_player_and_all_icons(self) -> None:
        stager = (
            ROOT / "tools/stage_physical_engine_entry_trace_wp943.py"
        ).read_text(encoding="utf-8")
        packager = (
            ROOT / "scripts/package-physical-engine-entry-trace-wp943.sh"
        ).read_text(encoding="utf-8")
        shared_stager = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        self.assertIn('work_package="WP-943"', stager)
        self.assertIn('version="01.77"', stager)
        self.assertIn("durable_engine_trace", stager)
        self.assertIn("401426ffe943a369", packager)
        for icon in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(icon, shared_stager)


if __name__ == "__main__":
    unittest.main()
