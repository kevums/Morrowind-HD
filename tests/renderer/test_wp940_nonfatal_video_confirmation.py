from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp625_handoff_trace import analyze as analyze_handoff
from tools.analyze_wp938_video_transition_trace import analyze as analyze_video
from tools.analyze_wp940_video_confirmation_trace import analyze as analyze_confirmation


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "reports/runtime/wp939-hardware-xmb-0001"


class Wp940NonfatalVideoConfirmationTest(unittest.TestCase):
    def test_wp939_physical_capture_is_archived_byte_exact(self) -> None:
        expected = {
            "openmw_ps3_wp470_entry.txt": "c01702ffbd28630563504ecf2851c1a36eda8fbc0aec9429beefffc30250143b",
            "openmw_ps3_wp475_rsx_sink.txt": "ad6c3ec3df12d1e051b59d4a318e179aeacdd0e158959be1348f4fd005c8a45d",
            "openmw_ps3_wp480_frame_lifecycle.txt": "38ab0648f3d59e2b871a78432d3ac00d2603ae7a73c9e2d7a53a8291c5cd94e8",
            "openmw_ps3_wp495_pregame_handoff.txt": "f52e5d3db4c235575814837a8e0a329da733365c65a8e5b8d9684f33a46789ab",
            "openmw_ps3_wp530_startup_trace.txt": "9bdb678ad45453c50d517ddf8d65fe043ef15e9a390f05ac7c26d119349b3037",
            "openmw_ps3_wp625_handoff_trace.txt": "a5409711482fa94de1194d95c4a38a1867d669d930ba1722ac3897732c896c0c",
            "openmw_ps3_wp936_rsx_init_trace.txt": "52f9632ed871c222a6c485b89f6c60b7e7f70665d46739893be126e75d07a222",
            "openmw_ps3_wp938_video_transition_trace.txt": "ff609ea81bf1297bdd8836ab280428a3e9f2a01a50ecf70d04fcd139a636aeaf",
        }
        for name, digest in expected.items():
            self.assertEqual(
                hashlib.sha256((CAPTURE / name).read_bytes()).hexdigest(), digest
            )

    def test_wp939_configured_and_registered_before_confirmation_failed(self) -> None:
        result = analyze_video(
            CAPTURE / "openmw_ps3_wp938_video_transition_trace.txt"
        )
        self.assertEqual(result["classification"], "video_transition_failed")
        self.assertEqual(result["failed_phase"], "target_confirm")
        self.assertEqual(
            [record["phase"] for record in result["records"]],
            ["begin", "target_configure", "target_buffers", "target_confirm"],
        )
        self.assertEqual(result["records"][0]["configured_resolution"], 1)
        self.assertEqual(result["records"][0]["target_resolution"], 2)
        self.assertEqual(result["records"][0]["pitch"], 7680)
        self.assertTrue(result["records"][0]["reused_adopted"])

    def test_wp939_latest_handoff_failed_before_sink_install(self) -> None:
        result = analyze_handoff(CAPTURE / "openmw_ps3_wp625_handoff_trace.txt")
        self.assertEqual(result["attempt_count"], 5)
        self.assertEqual(result["selected_attempt"], 5)
        latest = result["attempts"][4]
        self.assertEqual(latest["failing_operation"], "rsx_device_initialization")
        by_name = {record["name"]: record["value"] for record in latest["records"]}
        self.assertEqual(by_name["device_initialize_complete"], 0)
        self.assertEqual(by_name["sink_install_complete"], 0)
        self.assertEqual(by_name["frame_binding_complete"], 0)
        self.assertEqual(by_name["begin_return"], 0)

    def test_secondary_ready_files_are_not_later_wp939_boundaries(self) -> None:
        self.assertTrue((CAPTURE / "openmw_ps3_wp475_rsx_sink.txt").is_file())
        self.assertTrue((CAPTURE / "openmw_ps3_wp480_frame_lifecycle.txt").is_file())
        result = analyze_handoff(CAPTURE / "openmw_ps3_wp625_handoff_trace.txt")
        latest = result["attempts"][4]
        self.assertFalse(latest["handoff_succeeded"])
        self.assertFalse(latest["begin_returned"])

    def test_confirmation_is_diagnostic_after_native_transition_success(self) -> None:
        source = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        configure = source[
            source.index("bool RsxRenderDevice::configureVideo()"):
            source.index("bool RsxRenderDevice::restoreVideoMode()")
        ]
        self.assertNotIn('fail("target_confirm"', configure)
        self.assertIn('recordTransition("target_resolution_advisory"', configure)
        self.assertIn('recordTransition("target_state_advisory"', configure)
        self.assertIn('completeTransition("complete", mRequestedVideoResolution)', configure)

    def test_confirmation_decoder_distinguishes_match_and_advisory(self) -> None:
        matched = "OPENMW_PS3_VIDEO_CONFIRMATION schema=1 resolution_result=0 observed_size=1280x720 expected_size=1280x720 state_result=0 observed_resolution=0x02 expected_resolution=0x02 resolution_match=1 state_match=1 accepted=1\n"
        advisory = "OPENMW_PS3_VIDEO_CONFIRMATION schema=1 resolution_result=0 observed_size=1280x720 expected_size=1280x720 state_result=0 observed_resolution=0x01 expected_resolution=0x02 resolution_match=1 state_match=0 accepted=1\n"
        with tempfile.TemporaryDirectory() as temporary:
            first = Path(temporary) / "matched.txt"
            second = Path(temporary) / "advisory.txt"
            first.write_text(matched, encoding="utf-8", newline="\n")
            second.write_text(advisory, encoding="utf-8", newline="\n")
            matched_result = analyze_confirmation(first)
            advisory_result = analyze_confirmation(second)
        self.assertEqual(
            matched_result["classification"],
            "confirmation_matched_and_accepted",
        )
        self.assertEqual(
            advisory_result["classification"],
            "confirmation_advisory_accepted",
        )

    def test_forced_1080p_rpcs3_gate_reached_the_cabin(self) -> None:
        evidence = ROOT / "reports/runtime/wp940-owned-goty-nonfatal-video-confirmation-rpcs3-0002"
        result = json.loads((evidence / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(result["forced_initial_1080p"])
        self.assertTrue(result["changed_adopted_configure_before_register_observed"])
        self.assertTrue(result["video_confirmation_accepted"])
        self.assertTrue(result["owned_goty_all_masters_loaded"])
        self.assertTrue(result["cell_activation_observed"])
        self.assertTrue(result["native_world_presented"])
        self.assertTrue(result["wp940_gate_passed"])
        confirmation = analyze_confirmation(
            evidence / "openmw_ps3_wp940_video_confirmation_trace.txt"
        )
        self.assertEqual(
            confirmation["classification"],
            "confirmation_matched_and_accepted",
        )

    def test_wp941_hardware_package_is_exact_and_owner_safe(self) -> None:
        report = json.loads(
            (ROOT / "reports/dependencies/wp941-physical-single-player-video-confirmation-package.json")
            .read_text(encoding="utf-8")
        )
        package = ROOT / report["package"]["path"]
        self.assertEqual(package.stat().st_size, report["package"]["bytes"])
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            report["package"]["sha256"],
        )
        self.assertTrue(report["package"]["all_four_xmb_media_files_present"])
        self.assertFalse(report["package"]["game_content_files_present"])
        self.assertFalse(report["hardware_boundary"]["wp935_tes3mp_tested"])


if __name__ == "__main__":
    unittest.main()
