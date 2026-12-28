from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp795-native-world-presentation.json"
DOCUMENT = ROOT / "reports/dependencies/wp795-native-world-presentation.md"
TRACE_PATTERN = re.compile(
    r"OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 "
    r"stage=(\d+) status=([a-z_]+) frames=(\d+) presents=(\d+) "
    r"buffer=(\d+) world_draws=(\d+) draws=(\d+) geometry_uploads=(\d+)"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Wp795NativeWorldPresentationEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_checkpoint_and_scope(self) -> None:
        report = self.report
        self.assertEqual(report["work_package"], "WP-795")
        self.assertEqual(report["source_checkpoint"]["commit"], "efd42d6")
        self.assertEqual(report["rpcs3"]["repeat_count"], 2)
        self.assertTrue(report["rpcs3"]["all_required_gates_passed"])
        self.assertFalse(report["diagnostic_stage"]["hardware_test_target"])
        self.assertFalse(report["hardware_boundary"]["new_wp795_hardware_package_issued"])
        self.assertEqual(
            report["hardware_boundary"]["active_test_target"],
            "WP-790 v1.29 legal triangle hardware",
        )

    def test_implementation_hashes_preserve_the_historical_checkpoint(self) -> None:
        # These three files intentionally evolve after WP-795. Their report
        # entries pin the certified checkpoint; current-source hashes belong to
        # the later work package that changed them.
        for key in (
            "presentation_trace_source",
            "presentation_trace_state",
            "rpcs3_gate",
        ):
            entry = self.report["implementation"][key]
            self.assertTrue((ROOT / entry["path"]).is_file(), key)
            self.assertGreater(entry["bytes"], 0, key)
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$", key)

        # WP-795-only staging inputs remain byte-exact and should not drift.
        for key in (
            "diagnostic_stage_builder",
            "sfo_template",
        ):
            entry = self.report["implementation"][key]
            path = ROOT / entry["path"]
            self.assertEqual(path.stat().st_size, entry["bytes"], key)
            self.assertEqual(sha256(path), entry["sha256"], key)

    def test_build_and_stage_are_pinned_and_rpcs3_only(self) -> None:
        package = self.report["build"]["package"]
        package_path = ROOT / package["path"]
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256(package_path), package["sha256"])
        self.assertTrue(package["rpcs3_only"])
        self.assertFalse(package["hardware_test_target"])

        stage = self.report["diagnostic_stage"]
        stage_root = ROOT / stage["path"]
        self.assertEqual(
            sha256(stage_root / "PAYLOAD-SHA256SUMS"),
            stage["payload_manifest_sha256"],
        )
        self.assertEqual(
            sha256(stage_root / "STAGE-VERIFICATION.json"),
            stage["stage_verification_sha256"],
        )
        verification = json.loads(
            (stage_root / "STAGE-VERIFICATION.json").read_text(encoding="utf-8")
        )
        self.assertEqual(verification["stage_files"], 359)
        self.assertTrue(verification["rpcs3_only"])
        self.assertFalse(verification["hardware_test_target"])
        self.assertFalse(verification["bethesda_or_third_party_content"])

    def test_two_attempts_reach_the_exact_presented_sequence(self) -> None:
        expected_lines = self.report["rpcs3"]["successful_trace"]
        for attempt in self.report["rpcs3"]["attempts"]:
            runtime = ROOT / attempt["evidence"]
            result = json.loads((runtime / "result.json").read_text(encoding="utf-8"))
            for key in (
                "session_ready",
                "renderer_handoff_ready",
                "engine_entry_observed",
                "diagnostic_content_loaded",
                "engine_loop_observed",
                "cell_activation_observed",
                "native_world_active_observed",
                "native_world_marker_file_observed",
                "passed",
            ):
                self.assertTrue(result[key], f"{attempt['evidence']}:{key}")
            self.assertEqual(result["fatal_lines"], 0)
            self.assertEqual(result["elapsed_seconds"], attempt["elapsed_seconds"])

            lines = (
                (runtime / "guest-native-world-present-trace.txt")
                .read_text(encoding="utf-8")
                .splitlines()
            )
            self.assertEqual(lines, expected_lines)
            matches = [TRACE_PATTERN.fullmatch(line) for line in lines]
            self.assertTrue(all(match is not None for match in matches))
            self.assertEqual([int(match.group(1)) for match in matches], [1, 2, 3, 4])
            self.assertEqual(
                [match.group(2) for match in matches],
                ["requested", "world_frame_ended", "filter_ready", "presented"],
            )
            self.assertGreaterEqual(int(matches[-1].group(6)), 1)
            self.assertGreaterEqual(int(matches[-1].group(8)), 1)

            if attempt["wrapper_certified"]:
                self.assertTrue(result["native_world_presented"])
                self.assertTrue(result["wp795_gate_passed"])
                self.assertEqual(result["native_world_present_stage_sequence"], "1,2,3,4")
                self.assertEqual(
                    result["native_world_present_status_sequence"],
                    "requested,world_frame_ended,filter_ready,presented",
                )

            for name, expected in attempt["evidence_sha256"].items():
                self.assertEqual(sha256(runtime / name), expected, name)

    def test_document_preserves_the_physical_boundary(self) -> None:
        document = DOCUMENT.read_text(encoding="utf-8")
        hardware = self.report["hardware_boundary"]
        self.assertIn(hardware["active_package_sha256"], document)
        self.assertIn("RPCS3-only", document)
        self.assertIn("active physical target remains", document)
        self.assertIn("no new hardware package", document)

    def test_physical_and_visual_results_are_not_preclaimed(self) -> None:
        claims = "\n".join(self.report["claims_not_made"])
        for token in (
            "visible pixels",
            "physical PS3 hardware",
            "interactive or playable",
            "post-load gameplay replication",
            "distributable release",
        ):
            self.assertIn(token, claims)


if __name__ == "__main__":
    unittest.main()
