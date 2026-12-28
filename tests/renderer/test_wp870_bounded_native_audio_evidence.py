import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp870-bounded-native-audio-certification.json"


class Wp870BoundedNativeAudioEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_exact_bounded_native_audio_build_is_pinned(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-870")
        self.assertEqual(
            self.report["build"]["eboot_sha256"],
            "33144f944bafac960c6b9c2b8ab5293085725960b60d579931ac960ec2e0f0d5",
        )
        profile = self.report["native_audio_profile"]
        self.assertEqual(profile["source_budget"], 16)
        self.assertEqual(profile["initial_active_voice_budget"], 8)
        self.assertEqual(profile["voice_growth_block"], 8)
        self.assertEqual(profile["stream_buffers"], 3)
        self.assertEqual(profile["stream_queue_milliseconds"], 375)
        self.assertFalse(profile["efx_enabled"])

    def test_two_extended_rpcs3_runs_passed_with_real_owner_music(self) -> None:
        runs = self.report["rpcs3"]["runs"]
        self.assertEqual(len(runs), 2)
        for run in runs:
            self.assertTrue(run["gate_passed"])
            self.assertGreaterEqual(run["elapsed_seconds"], 180)
            self.assertEqual(run["fatal_lines"], 0)
            self.assertTrue(run["cell_enomem_recovered"])
        audio = self.report["audio_evidence"]
        self.assertTrue(audio["cell_audio_backend_opened"])
        self.assertTrue(audio["cell_audio_port_started"])
        self.assertTrue(audio["openal_device_opened"])
        self.assertTrue(audio["owner_mp3_opened"])
        self.assertEqual(len(audio["runs"]), 2)

    def test_frame_is_repeatable_and_all_runtime_gates_pass(self) -> None:
        frame = self.report["rpcs3"]["repeatable_color_frame"]
        self.assertEqual(frame["fnv1a64"], "1e8e77fdbb632a72")
        self.assertEqual(
            frame["sha256"],
            "6bb1ddc66989d3734423ac45bf58fd4e7f0e76de0011d482d7f07dc62ff6f2c5",
        )
        self.assertTrue(frame["identical_across_runs"])
        self.assertFalse(frame["depth_capture_identical_across_runs"])
        gates = self.report["rpcs3"]["all_runs"]
        for field in (
            "session_ready",
            "renderer_handoff_ready",
            "engine_loop_observed",
            "cell_activation_observed",
            "process_alive_after_grace",
            "all_three_masters_loaded",
            "native_world_readback_passed",
            "native_world_marker_file_observed",
        ):
            self.assertTrue(gates[field], field)

    def test_scope_does_not_overclaim_audio_or_hardware(self) -> None:
        scope = self.report["scope"]
        self.assertTrue(scope["native_music_stream_certified"])
        self.assertFalse(scope["dense_sfx_voice_mix_certified"])
        self.assertFalse(scope["hardware_test_requested"])
        self.assertFalse(self.report["diagnostic_stage"]["unattended_idle_vanity_enabled"])
        self.assertTrue(self.report["diagnostic_stage"]["manual_camera_mode_switch_enabled"])
        self.assertFalse(self.report["telemetry_followup"]["included_in_certified_eboot"])

if __name__ == "__main__":
    unittest.main()
