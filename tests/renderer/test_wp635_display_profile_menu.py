from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "platform" / "ps3" / "renderer" / "DisplayProfilePolicy.hpp"
INPUT_HPP = ROOT / "platform" / "ps3" / "input" / "PreGameInput.hpp"
INPUT_CPP = ROOT / "platform" / "ps3" / "input" / "PreGameInput.cpp"
PAGE_HPP = ROOT / "platform" / "ps3" / "input" / "PreGamePage.hpp"
PAGE_CPP = ROOT / "platform" / "ps3" / "input" / "PreGamePage.cpp"
PAGE_RENDERER = ROOT / "platform" / "ps3" / "input" / "PreGamePageRenderer.cpp"
EVIDENCE = ROOT / "reports" / "renderer" / "wp635-display-profile-menu.json"
ADR = ROOT / "docs" / "adr" / "0066-persistent-display-profile-and-stereo-depth-menu.md"


class Wp635DisplayProfileMenuTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policy = POLICY.read_text(encoding="utf-8")
        cls.input_hpp = INPUT_HPP.read_text(encoding="utf-8")
        cls.input_cpp = INPUT_CPP.read_text(encoding="utf-8")
        cls.page_hpp = PAGE_HPP.read_text(encoding="utf-8")
        cls.page_cpp = PAGE_CPP.read_text(encoding="utf-8")
        cls.page_renderer = PAGE_RENDERER.read_text(encoding="utf-8")
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")

    def test_exact_profile_and_depth_policy(self) -> None:
        for token in (
            "Hd720p60",
            "FullHd1080p30",
            "FramePacked720p30",
            "profile, 1280, 720, 1280, 720, 1, 60",
            "profile, 1920, 1080, 1920, 1080, 1, 30",
            "profile, 1280, 1470, 1280, 720, 2, 30",
            "StereoDepthMinimumStep = 0",
            "StereoDepthDefaultStep = 10",
            "StereoDepthMaximumStep = 20",
            "StereoDepthStepScale = 0.1F",
        ):
            self.assertIn(token, self.policy)
        self.assertEqual(len(self.evidence["display_profiles"]), 3)
        self.assertEqual(
            self.evidence["display_profiles"][2]["surface"], [1280, 1470]
        )
        self.assertEqual(self.evidence["stereo_depth"]["default_scale"], 1.0)

    def test_migrating_record_and_conditional_menu(self) -> None:
        for token in (
            "LegacyRecordVersion = 1",
            "DisplayRecordVersion = 2",
            "SessionRecordVersion = 3",
            "StereoLayoutsRecordVersion = 4",
            "RecordVersion = 5",
            "DisplayProfileMask = 0x1cU",
            "StereoDepthMask = 0x3eU",
            "GraphicsQualityMask = 0xc0U",
            "&& version != StereoLayoutsRecordVersion",
        ):
            self.assertIn(token, self.input_cpp)
        for token in (
            "PreviousDisplayProfile",
            "NextDisplayProfile",
            "DecreaseStereoDepth",
            "IncreaseStereoDepth",
            "showStereoDepth",
        ):
            self.assertIn(token, self.input_hpp)
        self.assertIn("std::array<PreGamePageRow, 9>", self.page_hpp)
        self.assertIn("PreGamePageRow::SessionMode", self.page_cpp)
        self.assertIn("PreGamePageRow::DisplayProfile", self.page_cpp)
        self.assertIn("PreGamePageRow::GraphicsQuality", self.page_cpp)
        self.assertIn("if (result.menu.showStereoDepth)", self.page_cpp)
        self.assertIn('return "DISPLAY PROFILE"', self.page_renderer)
        self.assertIn('return "STEREO DEPTH"', self.page_renderer)
        self.assertEqual(self.evidence["saved_record"]["read_versions"], [1, 2])
        self.assertEqual(self.evidence["pre_game"]["maximum_visible_rows"], 7)

    def test_scope_is_not_overclaimed_and_wp625_is_frozen(self) -> None:
        handoff = self.evidence["renderer_handoff"]
        self.assertTrue(all(value is False for value in handoff.values()))
        checkpoint = self.evidence["current_hardware_checkpoint"]
        self.assertTrue(checkpoint["unchanged"])
        self.assertTrue(checkpoint["trace_pending"])
        self.assertIn("does not", self.adr)
        self.assertIn("yet configure the PS3 video mode", self.adr)
        self.assertIn("WP-625 remains the current physical", self.adr)

    def test_locked_historical_source_identity(self) -> None:
        identity = self.evidence["source_identity"]
        historical_hashes = {
            "pre_game_input_header_sha256": "8174d32b254f7e2fb08cb4e7267c4eb57b7e665ce1ff0eb364417c24bc3803d9",
            "pre_game_input_source_sha256": "0fa5f17fe9cab5b860c21bfa29b503c6a8238478c517e46c80844ee29c0e44d4",
            "pre_game_page_header_sha256": "49f276cd165edf2156042bbf6819a19925afc5f6b711c9c1f26e2f52cab4d9cc",
            "pre_game_page_source_sha256": "837f1d8bfb8785577936c5f5c68bb56df317ff171d4350a39746d75d67d4b4d5",
            "pre_game_renderer_source_sha256": "8701757c934ddf98fd185b40d7c72e523e401c398b7e2be9bb6079c791ceba25",
        }
        for key, expected in historical_hashes.items():
            self.assertEqual(identity[key], expected)
        policy = identity["display_profile_policy"]
        commits = subprocess.check_output(
            ["git", "log", "--format=%H", "--", policy["path"]],
            cwd=ROOT,
            text=True,
        ).split()
        historical = [
            subprocess.check_output(
                ["git", "show", f"{commit}:{policy['path']}"], cwd=ROOT
            )
            for commit in commits
        ]
        self.assertTrue(
            any(
                len(blob) == policy["bytes"]
                and hashlib.sha256(blob).hexdigest() == policy["sha256"]
                for blob in historical
            )
        )


if __name__ == "__main__":
    unittest.main()
