from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp805-owned-morrowind-native-world-readback.json"


class Wp805OwnedMorrowindNativeWorldEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_scope_does_not_overclaim_full_goty_or_hardware(self) -> None:
        scope = self.report["scope"]
        self.assertEqual(scope["certified_content"], ["Morrowind.esm"])
        self.assertFalse(scope["full_goty_runtime_gate_passed"])
        self.assertTrue(scope["full_goty_stage_restored_after_ab_run"])
        self.assertFalse(scope["hardware_test_requested"])

    def test_reviewed_alias_remains_hash_specific_and_capture_is_absent(self) -> None:
        shader = self.report["root_causes_and_corrections"][
            "authentic_shader_permutation"
        ]
        self.assertEqual(
            shader["rejected_program_sha256"],
            "99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2",
        )
        self.assertTrue(shader["unknown_hashes_remain_fail_closed"])
        self.assertTrue(shader["review"]["material_texture_lighting_fog_alpha_paths_exact"])
        self.assertFalse(shader["temporary_source_capture_code_remaining"])
        source = (ROOT / "platform/ps3/osg/OsgProgramPermutation.cpp").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("UNKNOWN_SHADER_CAPTURE", source)

    def test_historical_implementation_hashes_match_report(self) -> None:
        entries = [
            self.report["root_causes_and_corrections"]["readback_allocation"][
                "render_device"
            ],
            self.report["root_causes_and_corrections"][
                "authentic_shader_permutation"
            ]["catalog"],
            self.report["root_causes_and_corrections"]["independent_ppm_contract"][
                "runner"
            ],
            self.report["owner_stage"]["builder"],
        ]
        for entry in entries:
            commits = subprocess.check_output(
                ["git", "log", "--format=%H", "--", entry["path"]],
                cwd=ROOT,
                text=True,
            ).split()
            self.assertTrue(
                any(
                    len(blob) == entry["bytes"]
                    and hashlib.sha256(blob).hexdigest() == entry["sha256"]
                    for blob in (
                        subprocess.check_output(
                            ["git", "show", f"{commit}:{entry['path']}"],
                            cwd=ROOT,
                        )
                        for commit in commits
                    )
                ),
                entry["path"],
            )

    def test_two_runs_pass_and_frames_are_identical(self) -> None:
        runs = self.report["rpcs3"]["runs"]
        self.assertEqual(len(runs), 2)
        for run in runs:
            self.assertTrue(run["wp795_gate_passed"])
            self.assertTrue(run["wp800_gate_passed"])
            self.assertEqual(run["world_draws"], 14)
            self.assertEqual(run["fatal_lines"], 0)
        frame = self.report["rpcs3"]["repeatable_frame"]
        self.assertTrue(frame["identical_across_runs"])
        self.assertLessEqual(
            frame["rgb_different_pixels"], frame["rgba_different_pixels"]
        )
        self.assertGreater(frame["world_region_nonblack_pixels"], 0)
        self.assertGreater(frame["depth_different_pixels"], 0)

    def test_owner_stage_is_restored_to_all_three_masters(self) -> None:
        self.assertEqual(
            self.report["owner_stage"]["content_order"],
            ["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"],
        )
        self.assertTrue(self.report["owner_stage"]["contains_bethesda_content"])
        self.assertFalse(self.report["owner_stage"]["distributable"])


if __name__ == "__main__":
    unittest.main()
