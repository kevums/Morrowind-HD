from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp942_engine_trace import analyze as analyze_engine
from tools.analyze_wp944_engine_constructor_trace import analyze as analyze_constructor


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "reports/runtime/wp943-hardware-xmb-0001"


class Wp944EngineConstructorTraceTest(unittest.TestCase):
    def test_wp943_capture_is_archived_byte_exact(self) -> None:
        expected = {
            "openmw_ps3_wp470_entry.txt": "c01702ffbd28630563504ecf2851c1a36eda8fbc0aec9429beefffc30250143b",
            "openmw_ps3_wp475_rsx_sink.txt": "ad6c3ec3df12d1e051b59d4a318e179aeacdd0e158959be1348f4fd005c8a45d",
            "openmw_ps3_wp480_frame_lifecycle.txt": "38ab0648f3d59e2b871a78432d3ac00d2603ae7a73c9e2d7a53a8291c5cd94e8",
            "openmw_ps3_wp495_pregame_handoff.txt": "f52e5d3db4c235575814837a8e0a329da733365c65a8e5b8d9684f33a46789ab",
            "openmw_ps3_wp530_startup_trace.txt": "b801bcb77e86da360eeb7f30346ad93386d8d64f09bd77a1415725d1aff3293c",
            "openmw_ps3_wp625_handoff_trace.txt": "58c33d50237193d74d077f51d667803c752bbd10d4b8fb32b7621f5e33887550",
            "openmw_ps3_wp936_rsx_init_trace.txt": "d7ab2dc4428b17430f5d08f382b37c017486712c6327a416beb26732b91a44a9",
            "openmw_ps3_wp938_video_transition_trace.txt": "46ed2e1b1c9c9fbeff365b2f1285a11d6f5e8d35b12323e4ad10c9be9284720f",
            "openmw_ps3_wp940_video_confirmation_trace.txt": "fc2b23daa34675cd4ef50bffb14ec63be4abd6a7422ba1966df11c3ea5faaa04",
            "openmw_ps3_wp942_engine_trace.txt": "01fa769269bfa7bd7531bc350f4c939e7e07f4bc84285de73ec1f9462cd45c24",
        }
        for name, digest in expected.items():
            self.assertEqual(
                hashlib.sha256((CAPTURE / name).read_bytes()).hexdigest(), digest
            )

    def test_wp943_stops_during_engine_construction(self) -> None:
        result = analyze_engine(CAPTURE / "openmw_ps3_wp942_engine_trace.txt")
        self.assertTrue(result["parser"]["valid"])
        self.assertEqual(result["classification"], "run_application_reached")
        self.assertEqual(result["last_stage"]["stage"], "configuration_manager_complete")

    def test_constructor_decoder_distinguishes_sdl_and_exception_boundaries(self) -> None:
        cases = {
            (1, 2, 3, 4, 5, 6): "member_initialization_reached",
            tuple(range(1, 13)): "sdl_init_entered_no_return",
            tuple(range(1, 14)): "sdl_init_returned",
            tuple(range(1, 16)): "constructor_allocation_completed",
            tuple(range(1, 14)) + (16,): "constructor_exception",
        }
        with tempfile.TemporaryDirectory() as temporary:
            for index, (sequences, classification) in enumerate(cases.items()):
                trace = Path(temporary) / f"trace-{index}.txt"
                trace.write_text(
                    "".join(
                        "OPENMW_PS3_ENGINE_CONSTRUCTOR schema=1 "
                        f"sequence={sequence} value=0\n"
                        for sequence in sequences
                    ),
                    encoding="utf-8",
                    newline="\n",
                )
                result = analyze_constructor(trace)
                self.assertTrue(result["parser"]["valid"])
                self.assertEqual(result["classification"], classification)

    def test_overlay_covers_initializers_body_and_sdl_init(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp944-ps3-engine-constructor-trace.patch"
        ).read_text(encoding="utf-8")
        header = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.hpp"
        ).read_text(encoding="utf-8")
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        for stage in (
            "AllocationBegin",
            "FirstMemberBegin",
            "EnvironmentComplete",
            "DepthOperationBegin",
            "ColorOperationComplete",
            "BodyEntered",
            "WasInitComplete",
            "SdlInitBegin",
            "SdlInitReturn",
            "ConstructorComplete",
            "AllocationException",
        ):
            self.assertIn(stage, header)
            self.assertIn(stage, overlay)
        self.assertIn("openmw_ps3_wp944_engine_constructor_trace.txt", source)

    def test_wp944_rpcs3_gate_and_wp945_package_are_exact(self) -> None:
        evidence = ROOT / (
            "reports/runtime/wp944-owned-goty-engine-constructor-trace-rpcs3-0001"
        )
        result = json.loads((evidence / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(result["wp944_gate_passed"])
        self.assertTrue(result["constructor_allocation_completed"])
        self.assertEqual(result["constructor_last_stage_sequence"], 15)
        self.assertEqual(result["native_world_readback_nonblack_pixels"], 8840)
        constructor = analyze_constructor(
            evidence / "openmw_ps3_wp944_engine_constructor_trace.txt"
        )
        self.assertEqual(
            constructor["classification"], "constructor_allocation_completed"
        )
        self.assertEqual(
            constructor["source"]["sha256"],
            "d711f09e24ba330913fe96ebd1ef533b4582818d63817bdce0c7d18bf3e4f9ec",
        )

        package = ROOT / (
            "artifacts/updates/wp945-v1.78-single-player-engine-constructor-trace/"
            "openmw-ps3-wp945-v1.78-single-player-engine-constructor-trace-update.gnpdrm.pkg"
        )
        self.assertEqual(package.stat().st_size, 26611264)
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            "b267640e8ecc11f9750fee9c67f0ff11ecad7ad91aad63ae5c05739f566054a2",
        )

    def test_wp945_sources_preserve_single_player_and_all_icons(self) -> None:
        stager = (
            ROOT / "tools/stage_physical_engine_constructor_trace_wp945.py"
        ).read_text(encoding="utf-8")
        packager = (
            ROOT / "scripts/package-physical-engine-constructor-trace-wp945.sh"
        ).read_text(encoding="utf-8")
        shared_stager = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        self.assertIn('work_package="WP-945"', stager)
        self.assertIn('version="01.78"', stager)
        self.assertIn("durable_constructor_trace", stager)
        self.assertIn("8af139c80f1ae181", packager)
        for icon in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(icon, shared_stager)


if __name__ == "__main__":
    unittest.main()
