from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp893-first-class-stereo-layouts.json"


class Wp893FirstClassStereoLayoutsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.display = (
            ROOT / "platform/ps3/renderer/DisplayProfilePolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.layout = (
            ROOT / "platform/ps3/renderer/StereoLayoutPolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )

    def test_profiles_are_distinct_and_saved(self) -> None:
        for token in (
            "FramePacked720p30",
            "FrameSequential720p30",
            "SideBySide1080p30",
            "StereoPresentationMode",
            "targetPresentationsPerSecond",
        ):
            self.assertIn(token, self.display)
        saved = self.report["saved_selection"]
        self.assertEqual(saved["current_record_version"], 4)
        self.assertEqual(saved["legacy_versions_decoded"], [1, 2, 3])

    def test_layouts_have_exact_presentation_shapes(self) -> None:
        self.assertIn("StereoPresentationMode::FramePacked", self.layout)
        self.assertIn("StereoPresentationMode::FrameSequential", self.layout)
        self.assertIn("StereoPresentationMode::SideBySide", self.layout)
        profiles = self.report["profiles"]
        self.assertEqual(profiles["frame_packed"]["surface"], [1280, 1470])
        self.assertEqual(profiles["frame_sequential"]["presentations_per_pair"], 2)
        self.assertEqual(profiles["side_by_side"]["composed_eye"], [640, 720])

    def test_rsx_compositors_are_connected(self) -> None:
        self.assertIn("compositeFramePackedEyeTargets();", self.device)
        self.assertIn("compositeSideBySideEyeTargets();", self.device)
        self.assertIn("compositeSequentialEyeTarget(0);", self.device)
        self.assertIn("compositeSequentialEyeTarget(1);", self.device)

    def test_isolated_rpcs3_contracts_pass(self) -> None:
        expected = {
            "side_by_side": ("0002", "presentations=4"),
            "frame_sequential": ("0003", "presentations=8"),
            "mono_regression": ("0004", "COMBINED_PROBE_RESULT passed=1"),
        }
        for key, (suffix, token) in expected.items():
            run = self.report["rpcs3"][key]
            self.assertTrue(run["passed"])
            evidence = ROOT / run["evidence"]
            self.assertTrue(evidence.name.endswith(suffix))
            tty = evidence / "TTY.log"
            contents = tty.read_text(encoding="utf-8")
            self.assertIn(token, contents)
            self.assertIn("COMBINED_PROBE_END failures=0", contents)
            normalized = contents.replace("\r\n", "\n").encode("utf-8")
            self.assertEqual(
                hashlib.sha256(normalized).hexdigest(), run["tty_lf_sha256"]
            )

    def test_physical_and_single_player_boundaries_remain_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["package_created"])
        self.assertFalse(hardware["hardware_test_requested"])
        self.assertFalse(hardware["physical_in_game_geometry_observed"])
        self.assertFalse(hardware["single_player_working_claimed"])
        self.assertFalse(hardware["tes3mp_working_claimed"])


if __name__ == "__main__":
    unittest.main()
