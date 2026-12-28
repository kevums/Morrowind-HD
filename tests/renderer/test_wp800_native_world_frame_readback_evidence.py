from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp800-native-world-frame-readback.json"
DOCUMENT = ROOT / "reports/dependencies/wp800-native-world-frame-readback.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Wp800NativeWorldFrameReadbackEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_checkpoint_repeatability_and_scope(self) -> None:
        report = self.report
        self.assertEqual(report["work_package"], "WP-800")
        self.assertEqual(report["source_checkpoint"]["commit"], "5f531a8")
        self.assertEqual(report["rpcs3"]["repeat_count"], 2)
        self.assertTrue(report["rpcs3"]["all_required_gates_passed"])
        self.assertTrue(report["rpcs3"]["identical_image_hashes"])
        self.assertFalse(report["diagnostic_stage"]["hardware_test_target"])
        self.assertFalse(report["hardware_boundary"]["new_wp800_hardware_package_issued"])

    def test_implementation_hashes(self) -> None:
        for key, entry in self.report["implementation"].items():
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
                key,
            )

    def test_package_and_stage_are_pinned_and_rpcs3_only(self) -> None:
        package = self.report["build"]["package"]
        package_path = ROOT / package["path"]
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256(package_path), package["sha256"])
        self.assertTrue(package["rpcs3_only"])
        self.assertFalse(package["hardware_test_target"])

        update_root = package_path.parent
        self.assertEqual(
            (update_root / "PAYLOAD-SHA256SUMS").stat().st_size,
            package["payload_manifest_bytes"],
        )
        self.assertEqual(
            sha256(update_root / "PAYLOAD-SHA256SUMS"),
            package["payload_manifest_sha256"],
        )
        param_sfo = update_root / "stage/PARAM.SFO"
        self.assertEqual(param_sfo.stat().st_size, package["param_sfo_bytes"])
        self.assertEqual(sha256(param_sfo), package["param_sfo_sha256"])

        stage = self.report["diagnostic_stage"]
        stage_root = ROOT / stage["path"]
        self.assertEqual(
            (stage_root / "PAYLOAD-SHA256SUMS").stat().st_size,
            stage["payload_manifest_bytes"],
        )
        self.assertEqual(
            sha256(stage_root / "PAYLOAD-SHA256SUMS"),
            stage["payload_manifest_sha256"],
        )
        self.assertEqual(
            (stage_root / "STAGE-VERIFICATION.json").stat().st_size,
            stage["stage_verification_bytes"],
        )
        self.assertEqual(
            sha256(stage_root / "STAGE-VERIFICATION.json"),
            stage["stage_verification_sha256"],
        )
        verification = json.loads(
            (stage_root / "STAGE-VERIFICATION.json").read_text(encoding="utf-8")
        )
        self.assertEqual(verification["stage_files"], stage["stage_files"])
        self.assertTrue(verification["rpcs3_only"])
        self.assertFalse(verification["hardware_test_target"])
        self.assertFalse(verification["bethesda_or_third_party_content"])

    def test_two_attempts_contain_identical_independently_verified_frames(self) -> None:
        expected = self.report["rpcs3"]["common_metrics"]
        images: list[bytes] = []
        for attempt in self.report["rpcs3"]["attempts"]:
            runtime = ROOT / attempt["evidence"]
            result = json.loads((runtime / "result.json").read_text(encoding="utf-8"))
            verification = json.loads(
                (runtime / "native-world-frame-verification.json").read_text(
                    encoding="utf-8"
                )
            )
            for key in (
                "session_ready",
                "renderer_handoff_ready",
                "engine_entry_observed",
                "diagnostic_content_loaded",
                "engine_loop_observed",
                "cell_activation_observed",
                "native_world_active_observed",
                "native_world_presented",
                "native_world_readback_passed",
                "native_world_readback_independent_matches_marker",
                "wp800_gate_passed",
                "passed",
            ):
                self.assertTrue(result[key], f"{attempt['evidence']}:{key}")
            self.assertTrue(result["rpcs3_disk_shader_cache_disabled"])
            self.assertEqual(result["fatal_lines"], 0)
            self.assertEqual(result["elapsed_seconds"], attempt["elapsed_seconds"])
            self.assertEqual(result["native_world_readback_width"], expected["width"])
            self.assertEqual(result["native_world_readback_height"], expected["height"])
            self.assertEqual(
                result["native_world_readback_different_pixels"],
                expected["different_pixels"],
            )
            self.assertEqual(
                result["native_world_readback_nonblack_pixels"],
                expected["nonblack_pixels"],
            )
            self.assertEqual(
                result["native_world_readback_world_region_nonblack_pixels"],
                expected["world_region_nonblack_pixels"],
            )
            self.assertEqual(
                result["native_world_readback_depth_different_pixels"],
                expected["depth_different_pixels"],
            )
            self.assertEqual(
                result["native_world_readback_image_hash"], expected["fnv1a64"]
            )
            self.assertEqual(
                result["native_world_readback_image_sha256"], expected["image_sha256"]
            )
            self.assertEqual(verification["world_region_bounds"], expected["world_region_bounds"])
            self.assertTrue(verification["valid"])
            self.assertTrue(verification["passed"])
            for name, digest in attempt["evidence_sha256"].items():
                self.assertEqual(sha256(runtime / name), digest, name)
            images.append((runtime / "guest-native-world-frame.ppm").read_bytes())
        self.assertEqual(images[0], images[1])

    def test_contract_rejects_hardware_and_release_overclaim(self) -> None:
        contract = self.report["readback_contract"]
        self.assertEqual(contract["marker_schema"], 2)
        self.assertEqual(contract["nonblack_luma_threshold"], 16)
        self.assertTrue(contract["requires_alternate_buffer_difference"])
        self.assertTrue(contract["requires_depth_buffer_difference"])
        claims = "\n".join(self.report["claims_not_made"])
        for token in (
            "physical PS3 hardware",
            "physical-hardware test target",
            "interactive or playable",
            "post-load gameplay replication",
            "distributable release",
        ):
            self.assertIn(token, claims)

    def test_document_preserves_active_wp790_hardware_boundary(self) -> None:
        document = DOCUMENT.read_text(encoding="utf-8")
        unwrapped_document = document.replace("\n", " ")
        hardware = self.report["hardware_boundary"]
        self.assertIn(hardware["active_package_sha256"], document)
        self.assertIn("RPCS3-only", document)
        self.assertIn("active physical target remains", document)
        self.assertIn("No new hardware package", unwrapped_document)
        self.assertIn("No hardware test is requested for WP-800", unwrapped_document)


if __name__ == "__main__":
    unittest.main()
