from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp625_handoff_trace import analyze as analyze_handoff
from tools.analyze_wp936_rsx_init_trace import analyze as analyze_rsx_init
from tools.analyze_wp938_video_transition_trace import analyze as analyze_video


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "reports/runtime/wp937-hardware-xmb-0001"


class Wp938AdoptedVideoHandoffTest(unittest.TestCase):
    def test_wp937_physical_capture_is_archived_byte_exact(self) -> None:
        expected = {
            "openmw_ps3_wp495_pregame_handoff.txt": "f52e5d3db4c235575814837a8e0a329da733365c65a8e5b8d9684f33a46789ab",
            "openmw_ps3_wp530_startup_trace.txt": "8696577244f86b9eaa1ffddc7df52284f377516357cd2155811bdbd38d780e4d",
            "openmw_ps3_wp625_handoff_trace.txt": "bce140cd37758a4803e8b1a847cfa9ff6351385303ec1992398a6d38524f9575",
            "openmw_ps3_wp936_rsx_init_trace.txt": "52f9632ed871c222a6c485b89f6c60b7e7f70665d46739893be126e75d07a222",
        }
        for name, digest in expected.items():
            self.assertEqual(
                hashlib.sha256((CAPTURE / name).read_bytes()).hexdigest(), digest
            )

    def test_wp937_latest_attempt_failed_inside_video_configuration(self) -> None:
        handoff = analyze_handoff(CAPTURE / "openmw_ps3_wp625_handoff_trace.txt")
        self.assertTrue(handoff["parser"]["valid"])
        self.assertEqual(handoff["attempt_count"], 4)
        self.assertEqual(handoff["selected_attempt"], 4)
        selected = handoff["attempts"][3]
        self.assertEqual(selected["failing_operation"], "rsx_device_initialization")
        self.assertEqual(selected["first_failed_result"]["sequence"], 14)
        rsx = analyze_rsx_init(CAPTURE / "openmw_ps3_wp936_rsx_init_trace.txt")
        self.assertEqual(rsx["classification"], "rsx_initialization_stage_failed")
        self.assertEqual(rsx["failed_stage"], "video_configure")

    def test_wp937_was_single_player_and_never_reached_engine(self) -> None:
        marker = (CAPTURE / "openmw_ps3_wp495_pregame_handoff.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("session_mode=0", marker)
        self.assertNotIn("openmw_ps3_wp705_tes3mp_session.txt", {
            path.name for path in CAPTURE.iterdir()
        })
        self.assertFalse((CAPTURE / "openmw_ps3_wp800_native_world_readback.txt").exists())

    def test_adopted_handoff_has_three_explicit_strategies(self) -> None:
        policy = (
            ROOT / "platform/ps3/renderer/VideoModeTransitionPolicy.hpp"
        ).read_text(encoding="utf-8")
        test = (
            ROOT / "tests/renderer/test_video_mode_transition_policy.cpp"
        ).read_text(encoding="utf-8")
        for token in (
            "RetainAdopted",
            "ConfigureThenRegisterAdopted",
            "RegisterThenConfigureRuntime",
        ):
            self.assertIn(token, policy)
            self.assertIn(token, test)

    def test_identical_adopted_mode_skips_reconfigure_and_registration(self) -> None:
        source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        configure = source[
            source.index("bool RsxRenderDevice::configureVideo()"):
            source.index("bool RsxRenderDevice::restoreVideoMode()")
        ]
        retained = configure.index("RetainAdopted")
        retained_complete = configure.index('completeTransition("retained_adopted"')
        first_configure_call = configure.index("if (!configure(", retained)
        self.assertLess(retained_complete, first_configure_call)

    def test_changed_adopted_mode_configures_before_registration(self) -> None:
        source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        configure = source[
            source.index("bool RsxRenderDevice::configureVideo()"):
            source.index("bool RsxRenderDevice::restoreVideoMode()")
        ]
        branch = configure[configure.index("ConfigureThenRegisterAdopted"):]
        self.assertLess(branch.index("if (!configure("), branch.index("if (!registerRuntime("))

    def test_video_trace_decoder_handles_retention_and_failure(self) -> None:
        retained_text = """OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=1 phase=begin result=0 configured=0x04 target=0x04 pitch=5120 capacity_height=720 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=2 phase=retained_state result=0 configured=0x04 target=0x04 pitch=5120 capacity_height=720 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=3 phase=retained_adopted result=0 configured=0x04 target=0x04 pitch=5120 capacity_height=720 reused_adopted=1
"""
        failed_text = """OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=1 phase=begin result=0 configured=0x05 target=0x04 pitch=7680 capacity_height=1080 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=2 phase=target_configure result=-2147418105 configured=0x05 target=0x04 pitch=7680 capacity_height=1080 reused_adopted=1
"""
        with tempfile.TemporaryDirectory() as temporary:
            retained = Path(temporary) / "retained.txt"
            failed = Path(temporary) / "failed.txt"
            retained.write_text(retained_text, encoding="utf-8", newline="\n")
            failed.write_text(failed_text, encoding="utf-8", newline="\n")
            retained_result = analyze_video(retained)
            failed_result = analyze_video(failed)
        self.assertEqual(
            retained_result["classification"], "video_transition_completed"
        )
        self.assertEqual(failed_result["classification"], "video_transition_failed")
        self.assertEqual(failed_result["failed_phase"], "target_configure")

    def test_video_trace_decoder_accepts_nonfatal_confirmation_advisory(self) -> None:
        text = """OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=1 phase=begin result=0 configured=0x01 target=0x02 pitch=7680 capacity_height=1080 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=2 phase=target_configure result=0 configured=0x02 target=0x02 pitch=7680 capacity_height=1080 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=3 phase=target_buffers result=0 configured=0x02 target=0x02 pitch=7680 capacity_height=1080 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=4 phase=target_state_advisory result=-1 configured=0x02 target=0x02 pitch=7680 capacity_height=1080 reused_adopted=1
OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=1 sequence=5 phase=complete result=0 configured=0x02 target=0x02 pitch=7680 capacity_height=1080 reused_adopted=1
"""
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "advisory.txt"
            trace.write_text(text, encoding="utf-8", newline="\n")
            result = analyze_video(trace)
        self.assertEqual(
            result["classification"],
            "video_transition_completed_with_advisory",
        )
        self.assertIsNone(result["failed_phase"])
        self.assertEqual(result["advisory_phases"], ["target_state_advisory"])


if __name__ == "__main__":
    unittest.main()
