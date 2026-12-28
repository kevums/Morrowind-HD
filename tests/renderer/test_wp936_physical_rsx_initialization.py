from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp625_handoff_trace import analyze as analyze_handoff
from tools.analyze_wp936_rsx_init_trace import analyze as analyze_rsx_init


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "reports/runtime/wp934-hardware-xmb-0001"


class Wp936PhysicalRsxInitializationTest(unittest.TestCase):
    def test_archived_physical_files_are_byte_exact(self) -> None:
        expected = {
            "openmw_ps3_wp475_rsx_sink.txt": "ad6c3ec3df12d1e051b59d4a318e179aeacdd0e158959be1348f4fd005c8a45d",
            "openmw_ps3_wp480_frame_lifecycle.txt": "38ab0648f3d59e2b871a78432d3ac00d2603ae7a73c9e2d7a53a8291c5cd94e8",
            "openmw_ps3_wp495_pregame_handoff.txt": "f52e5d3db4c235575814837a8e0a329da733365c65a8e5b8d9684f33a46789ab",
            "openmw_ps3_wp530_startup_trace.txt": "e150c458c8f8a2be8b1c174331cd5df26785e7057d1ee59ff82506df9c115a74",
            "openmw_ps3_wp625_handoff_trace.txt": "2df19f5ff550f9601c65b59ac3b2d568dca57b91819f1406c0abf090f1a525e0",
        }
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((CAPTURE / name).read_bytes()).hexdigest(), digest)

    def test_latest_physical_attempt_failed_device_initialization_cleanly(self) -> None:
        startup = analyze_handoff(CAPTURE / "openmw_ps3_wp530_startup_trace.txt")
        handoff = analyze_handoff(CAPTURE / "openmw_ps3_wp625_handoff_trace.txt")
        for result in (startup, handoff):
            self.assertTrue(result["parser"]["valid"])
            self.assertEqual(result["classification"], "handoff_reported_failure_cleanup_completed")
            self.assertEqual(result["failing_operation"], "rsx_device_initialization")
            selected = result["attempts"][result["selected_attempt"] - 1]
            self.assertEqual(selected["first_failed_result"]["sequence"], 14)
            self.assertEqual(selected["last_stage"], {
                "line": selected["last_stage"]["line"],
                "sequence": 32,
                "name": "begin_return",
                "value": 0,
            })

    def test_capture_was_single_player_not_tes3mp(self) -> None:
        marker = (CAPTURE / "openmw_ps3_wp495_pregame_handoff.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("session_mode=0", marker)
        self.assertNotIn("openmw_ps3_wp705_tes3mp_session.txt", {
            path.name for path in CAPTURE.iterdir()
        })

    def test_mono_skips_unused_full_resolution_eye_targets(self) -> None:
        source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        render_targets = source[source.index("bool RsxRenderDevice::initializeRenderTargets()") :]
        skip = render_targets.index("if (!mStereoActive)\n            return true;")
        eye_loop = render_targets.index("for (RenderTarget& target : mEyeTargets)")
        self.assertLess(skip, eye_loop)
        self.assertIn("14,745,600 bytes", render_targets[:eye_loop])
        self.assertEqual(2 * 1280 * 720 * 4 * 2, 14_745_600)

    def test_rsx_initializer_has_durable_substage_boundaries(self) -> None:
        source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        self.assertIn("/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt", source)
        for stage in (
            "video_plan", "display_surfaces", "video_configure", "probe_shaders",
            "probe_geometry", "presentation_filter_geometry", "probe_texture",
            "state_geometry", "render_targets", "composition_geometry",
            "upload_arena", "native_world",
        ):
            self.assertIn(f'runStage("{stage}"', source)
        self.assertIn('recordInitialization(stage, "begin", false)', source)
        self.assertIn('recordInitialization(stage, "complete", succeeded)', source)

    def test_session_selector_overwrites_rolling_update_state(self) -> None:
        source = (ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp").read_text(
            encoding="utf-8"
        )
        self.assertIn('/app_home/openmw/session-mode.txt', source)
        self.assertIn('std::strcmp(value, "single-player")', source)
        self.assertIn('std::strcmp(value, "tes3mp")', source)
        self.assertIn("if (!explicitSessionSelector)", source)
        self.assertIn("automateSinglePlayer = legacySinglePlayerSentinel", source)

    def test_rsx_trace_decoder_reports_failure_and_success(self) -> None:
        failed_text = """OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=1 stage=initialize phase=begin value=0 display_profile=0 stereo_mode=0
OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=2 stage=context phase=complete value=1 display_profile=0 stereo_mode=0
OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=3 stage=render_targets phase=begin value=0 display_profile=0 stereo_mode=0
OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=4 stage=render_targets phase=complete value=0 display_profile=0 stereo_mode=0
"""
        passed_text = """OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=1 stage=initialize phase=begin value=0 display_profile=0 stereo_mode=0
OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=2 stage=context phase=complete value=1 display_profile=0 stereo_mode=0
OPENMW_PS3_RSX_INIT_STAGE schema=1 sequence=3 stage=initialize phase=complete value=1 display_profile=0 stereo_mode=0
"""
        with tempfile.TemporaryDirectory() as temporary:
            failed = Path(temporary) / "failed.txt"
            passed = Path(temporary) / "passed.txt"
            failed.write_text(failed_text, encoding="utf-8", newline="\n")
            passed.write_text(passed_text, encoding="utf-8", newline="\n")
            failed_result = analyze_rsx_init(failed)
            passed_result = analyze_rsx_init(passed)
        self.assertEqual(failed_result["classification"], "rsx_initialization_stage_failed")
        self.assertEqual(failed_result["failed_stage"], "render_targets")
        self.assertEqual(passed_result["classification"], "rsx_initialization_completed")
        self.assertIsNone(passed_result["failed_stage"])


if __name__ == "__main__":
    unittest.main()
