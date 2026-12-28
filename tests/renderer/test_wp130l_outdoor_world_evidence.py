from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130l-outdoor-world-replay.json"
DEVICE_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
CAPTURE_SCRIPT = ROOT / "scripts" / "capture-openmw-live-cull.sh"


class OutdoorWorldEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.device_cpp = DEVICE_CPP.read_text(encoding="utf-8")
        cls.capture_script = CAPTURE_SCRIPT.read_text(encoding="utf-8")

    def test_capture_launcher_retains_interior_default_and_adds_exterior(self) -> None:
        implementation = self.evidence["implementation"]
        self.assertEqual(implementation["default_scene"], "interior")
        self.assertEqual(implementation["capture_script_scene_selector"],
                         ["interior", "exterior"])
        self.assertIn('scene="${6:-interior}"', self.capture_script)
        self.assertIn('start_cell="Seyda Neen"', self.capture_script)
        self.assertIn("wp110-exterior.omwscripts", self.capture_script)

    def test_consumer_validation_is_scene_neutral_but_not_empty(self) -> None:
        self.assertIn("info.geometryCount != 0 && info.textureCount != 0",
                      self.device_cpp)
        self.assertIn("info.packetCount != 0 && info.triangleCount != 0",
                      self.device_cpp)
        self.assertIn("info.fileBytes == fixtureSize", self.device_cpp)
        self.assertNotIn("info.geometryCount == 168", self.device_cpp)
        self.assertTrue(self.evidence["implementation"]["parser_validates_container_bounds"])

    def test_outdoor_capture_and_host_replay_totals_match(self) -> None:
        capture = self.evidence["live_capture"]
        replay = self.evidence["host_replay"]
        self.assertTrue(replay["passed"])
        for key in ("geometry", "textures", "packets", "triangles"):
            self.assertEqual(capture[key], replay[key])
        self.assertEqual(capture["fixture_bytes"], replay["bytes_consumed"])
        self.assertEqual(capture["packets"], 242)
        self.assertEqual(capture["triangles"], 23776)

    def test_three_active_rpcs3_runs_are_exact(self) -> None:
        runs = self.evidence["final_rpcs3_runs"]
        self.assertEqual(len(runs), 3)
        self.assertTrue(all(run["live_world_passed"] for run in runs))
        self.assertTrue(all(run["draws"] == 242 for run in runs))
        self.assertTrue(all(run["draws_rejected"] == 0 for run in runs))
        self.assertTrue(all(run["non_clear_samples"] == 2302 for run in runs))
        self.assertEqual(len({run["sample_hash"] for run in runs}), 1)
        self.assertEqual(len({run["image_hash"] for run in runs}), 1)
        self.assertTrue(runs[0]["full_probe_passed"])

    def test_shadow_producer_and_hardware_boundaries_remain_open(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["live_outdoor_main_camera_capture"])
        self.assertTrue(boundary["three_shadow_bindings_and_matrix_values_observed"])
        self.assertFalse(boundary["orthographic_caster_traversals_retained"])
        self.assertFalse(boundary["live_shadow_maps_sampled"])
        self.assertFalse(boundary["distinct_outdoor_cascades"])
        self.assertFalse(boundary["frame_packed_stereo"])
        self.assertFalse(boundary["physical_console"])
        self.assertFalse(boundary["performance_claim"])

    def test_rolling_update_is_two_file_delta(self) -> None:
        update = self.evidence["rolling_update"]
        self.assertEqual(update["label"], "wp130-v0.37-outdoor-world")
        self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(update["package_bytes"], 2218096)


if __name__ == "__main__":
    unittest.main()
