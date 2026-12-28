from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp944_engine_constructor_trace import analyze as analyze_constructor
from tools.analyze_wp946_sdl_initialization_trace import analyze as analyze_sdl


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "reports/runtime/wp945-hardware-xmb-0001"


class Wp946SdlInitializationTraceTest(unittest.TestCase):
    def test_wp945_capture_is_archived_byte_exact(self) -> None:
        expected = {
            "openmw_ps3_wp470_entry.txt": "c01702ffbd28630563504ecf2851c1a36eda8fbc0aec9429beefffc30250143b",
            "openmw_ps3_wp475_rsx_sink.txt": "ad6c3ec3df12d1e051b59d4a318e179aeacdd0e158959be1348f4fd005c8a45d",
            "openmw_ps3_wp480_frame_lifecycle.txt": "38ab0648f3d59e2b871a78432d3ac00d2603ae7a73c9e2d7a53a8291c5cd94e8",
            "openmw_ps3_wp495_pregame_handoff.txt": "f52e5d3db4c235575814837a8e0a329da733365c65a8e5b8d9684f33a46789ab",
            "openmw_ps3_wp530_startup_trace.txt": "0f733575b8d561ed00c827701784973bdf460b9891ffd3930a4ca99f55674f12",
            "openmw_ps3_wp625_handoff_trace.txt": "aea4622192374c5cdfc98a4092320d40692eaa2ba915f39a08c128fa8e1efc81",
            "openmw_ps3_wp936_rsx_init_trace.txt": "d7ab2dc4428b17430f5d08f382b37c017486712c6327a416beb26732b91a44a9",
            "openmw_ps3_wp938_video_transition_trace.txt": "46ed2e1b1c9c9fbeff365b2f1285a11d6f5e8d35b12323e4ad10c9be9284720f",
            "openmw_ps3_wp940_video_confirmation_trace.txt": "fc2b23daa34675cd4ef50bffb14ec63be4abd6a7422ba1966df11c3ea5faaa04",
            "openmw_ps3_wp942_engine_trace.txt": "01fa769269bfa7bd7531bc350f4c939e7e07f4bc84285de73ec1f9462cd45c24",
            "openmw_ps3_wp944_engine_constructor_trace.txt": "808638242496d7abf66d06b0fd4612d3dac9769057af8d7abc0f4ac1d12029ea",
        }
        for name, digest in expected.items():
            self.assertEqual(
                hashlib.sha256((CAPTURE / name).read_bytes()).hexdigest(), digest
            )

    def test_wp945_stops_inside_sdl_init(self) -> None:
        result = analyze_constructor(
            CAPTURE / "openmw_ps3_wp944_engine_constructor_trace.txt"
        )
        self.assertTrue(result["parser"]["valid"])
        self.assertEqual(result["classification"], "sdl_init_entered_no_return")
        self.assertEqual(result["last_stage"]["sequence"], 12)
        self.assertEqual(result["last_stage"]["value"], 1090080)

    def test_decoder_localizes_each_nonreturn_boundary(self) -> None:
        cases = {
            2: "video_entered_no_return",
            4: "joystick_entered_no_return",
            6: "game_controller_entered_no_return",
            8: "sensor_entered_no_return",
            10: "all_subsystems_initialized",
        }
        with tempfile.TemporaryDirectory() as temporary:
            for last, classification in cases.items():
                trace = Path(temporary) / f"trace-{last}.txt"
                trace.write_text(
                    "".join(
                        "OPENMW_PS3_SDL_INITIALIZATION schema=1 "
                        f"sequence={sequence} value=0\n"
                        for sequence in range(1, last + 1)
                    ),
                    encoding="utf-8",
                    newline="\n",
                )
                result = analyze_sdl(trace)
                self.assertTrue(result["parser"]["valid"])
                self.assertEqual(result["classification"], classification)

    def test_decoder_accepts_terminal_failure_and_decodes_negative_return(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "failure.txt"
            trace.write_text(
                "OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=1 value=1090080\n"
                "OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=2 value=1048608\n"
                "OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=3 value=4294967295\n"
                "OPENMW_PS3_SDL_INITIALIZATION schema=1 sequence=11 value=1048608\n",
                encoding="utf-8",
                newline="\n",
            )
            result = analyze_sdl(trace)
            self.assertTrue(result["parser"]["valid"])
            self.assertEqual(result["classification"], "subsystem_returned_failure")
            self.assertEqual(result["records"][2]["signed_value"], -1)

    def test_cell_contract_splits_same_subsystems_and_uses_durable_trace(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp946-ps3-sdl-subsystem-trace.patch"
        ).read_text(encoding="utf-8")
        header = (ROOT / "platform/ps3/renderer/GameShellBootstrap.hpp").read_text(
            encoding="utf-8"
        )
        source = (ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp").read_text(
            encoding="utf-8"
        )
        for subsystem in (
            "SDL_INIT_VIDEO | SDL_INIT_NOPARACHUTE",
            "SDL_INIT_JOYSTICK",
            "SDL_INIT_GAMECONTROLLER",
            "SDL_INIT_SENSOR",
        ):
            self.assertIn(subsystem, overlay)
        self.assertIn("SDL_QuitSubSystem(initializedFlags)", overlay)
        self.assertIn("SdlInitializationStage", header)
        self.assertIn("openmw_ps3_wp946_sdl_initialization_trace.txt", source)

    def test_wp946_accepted_rpcs3_gate_is_exact(self) -> None:
        evidence = ROOT / (
            "reports/runtime/wp946-owned-goty-sdl-subsystem-trace-rpcs3-0002"
        )
        result = json.loads((evidence / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(result["wp946_gate_passed"])
        self.assertTrue(result["sdl_all_subsystems_initialized"])
        self.assertTrue(result["constructor_allocation_completed"])
        self.assertEqual(result["sdl_initialization_trace_record_count"], 10)
        self.assertEqual(result["native_world_present_geometry_uploads"], 354)
        self.assertEqual(result["native_world_readback_nonblack_pixels"], 8734)
        trace = analyze_sdl(
            evidence / "openmw_ps3_wp946_sdl_initialization_trace.txt"
        )
        self.assertEqual(trace["classification"], "all_subsystems_initialized")
        self.assertEqual(
            trace["source"]["sha256"],
            "77b77e4f15ef017175d05c01455fc195139b339c63d405c330a87dc899ea3700",
        )

    def test_wp947_package_is_exact_single_player_and_has_all_icons(self) -> None:
        package = ROOT / (
            "artifacts/updates/wp947-v1.79-single-player-sdl-subsystem-trace/"
            "openmw-ps3-wp947-v1.79-single-player-sdl-subsystem-trace-update.gnpdrm.pkg"
        )
        self.assertEqual(package.stat().st_size, 26611376)
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            "41288126a048e4cc90127b27495a935a8c1fc5eee3f7be0ed8c02988b62b4ffc",
        )
        stager = (
            ROOT / "tools/stage_physical_sdl_subsystem_trace_wp947.py"
        ).read_text(encoding="utf-8")
        packager = (
            ROOT / "scripts/package-physical-sdl-subsystem-trace-wp947.sh"
        ).read_text(encoding="utf-8")
        shared_stager = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        self.assertIn('work_package="WP-947"', stager)
        self.assertIn('version="01.79"', stager)
        self.assertIn("durable_sdl_initialization_trace", stager)
        self.assertIn("93dfdee6c6aaa1d8", packager)
        for icon in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(icon, shared_stager)


if __name__ == "__main__":
    unittest.main()
