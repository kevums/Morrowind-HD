from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = (
    ROOT
    / "reports"
    / "dependencies"
    / "wp785-legal-triangle-native-world-submission.json"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Wp785LegalTriangleNativeWorldSubmissionEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_certificate_boundary(self) -> None:
        report = self.report
        self.assertEqual(report["work_package"], "WP-785")
        self.assertEqual(
            report["status"],
            "legal_triangle_native_world_submission_gate_passed_twice_in_rpcs3",
        )
        self.assertEqual(report["source_checkpoint"]["commit"], "6f6f171")
        self.assertEqual(report["verification"]["repeat_count"], 2)
        self.assertTrue(
            report["verification"]["physical_hardware_test_now_meaningful"]
        )
        self.assertTrue(
            report["verification"]["hardware_diagnostic_package_preparation_required"]
        )

    def test_historical_implementation_hashes(self) -> None:
        implementation = self.report["implementation"]
        expected = {
            "platform/ps3/osg/OsgNativeWorldBridge.cpp": (13308, "319773ab9fac0a35fdf20f61ccd40d82282cd41ebd2f172d5887e4d8c31d10b1"),
            "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp": (2926, "66917e42b6e788419c0bf9761fa0c7d841c4d62ee94bfe28d983df7e11ffa774"),
            "scripts/run-game-shell-rpcs3-wp705.ps1": (15331, "d71608b72cd4cdbb3221daef5d06d224fc03f0cd769d42cb67174556c2b919c2"),
            "tools/create_minimal_omwgame.py": (26940, "0a59f203451e1d4e24e17a9cfe0533e9ec8d5174283342ec380969cfc67df87e"),
            "tools/create_minimal_nif_triangle.py": (9314, "b98d745ebe9369a06d61b6dbab28f8768c9e33ecde52758df908fb8a20e2e834"),
            "tools/create_minimal_dds_white.py": (2400, "e87b9a4e24e1b189b488700ee11a766992e0afb0e2df57642b3633df5225f213"),
            "tools/stage_triangle_cell_rpcs3_wp785.py": (6022, "5c7b309433f2ede05621cf0068563e7218bc91e85759f8c7e12aa5b1e3f3093a"),
        }
        entries = [
            implementation["native_world_bridge"],
            implementation["reviewed_shader_alias"],
            implementation["rpcs3_runner"],
            *implementation["generators"],
        ]
        for entry in entries:
            path = ROOT / entry["path"]
            self.assertTrue(path.is_file())
            self.assertEqual((entry["bytes"], entry["sha256"]), expected[entry["path"]])

    def test_fixture_and_package_hashes(self) -> None:
        fixture = self.report["fixture"]
        for key in ("esm", "triangle", "texture", "settings"):
            entry = fixture[key]
            path = ROOT / entry["path"]
            self.assertEqual(path.stat().st_size, entry["bytes"])
            self.assertEqual(sha256(path), entry["sha256"])

        package = self.report["build"]["package"]
        package_path = ROOT / package["path"]
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256(package_path), package["sha256"])
        self.assertFalse(package["contains_diagnostic_fixture"])
        self.assertFalse(package["hardware_test_target"])

    def test_reviewed_alias_is_narrow_and_capture_is_pinned(self) -> None:
        alias = self.report["implementation"]["reviewed_shader_alias"]
        self.assertEqual(alias["canonical_program"], "WorldLit")
        self.assertTrue(alias["unknown_hashes_remain_fail_closed"])
        self.assertEqual(alias["source_difference"]["count"], 5)
        self.assertFalse(
            alias["source_difference"][
                "material_lighting_texture_or_shadow_active_path_difference"
            ]
        )
        capture = alias["runtime_capture"]
        capture_path = ROOT / capture["path"]
        self.assertEqual(capture_path.stat().st_size, capture["bytes"])
        self.assertEqual(sha256(capture_path), capture["sha256"])

    def test_both_rpcs3_attempts_pass_the_strict_gate(self) -> None:
        rpcs3 = self.report["rpcs3"]
        marker = rpcs3["active_marker"]
        self.assertEqual(len(rpcs3["attempts"]), 2)
        for attempt in rpcs3["attempts"]:
            runtime = ROOT / attempt["evidence"]
            result = json.loads((runtime / "result.json").read_text(encoding="utf-8"))
            for key in (
                "session_ready",
                "renderer_handoff_ready",
                "engine_entry_observed",
                "diagnostic_content_loaded",
                "new_game_start_observed",
                "interior_change_observed",
                "cell_activation_observed",
                "process_alive_after_grace",
                "engine_loop_observed",
                "native_world_active_observed",
                "passed",
            ):
                self.assertTrue(result[key], key)
                self.assertTrue(attempt[key], key)
            self.assertEqual(result["fatal_lines"], 0)
            self.assertEqual(result["elapsed_seconds"], attempt["elapsed_seconds"])
            self.assertIn(marker, (runtime / "TTY.log").read_text(encoding="utf-8"))
            for name, expected in attempt["evidence_sha256"].items():
                self.assertEqual(sha256(runtime / name), expected, name)

    def test_claim_limits_remain_explicit(self) -> None:
        claims = "\n".join(self.report["claims_not_made"])
        for token in (
            "visible pixels",
            "interactive or playable",
            "post-load gameplay replication",
            "physical PS3 hardware",
            "every world draw",
            "distributable",
        ):
            self.assertIn(token, claims)


if __name__ == "__main__":
    unittest.main()
