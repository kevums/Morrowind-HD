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
    / "wp790-legal-triangle-hardware-handoff.json"
)
HARDWARE_DOC = ROOT / "docs" / "wp790-hardware-legal-triangle-check.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Wp790LegalTriangleHardwareHandoffEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_handoff_boundary(self) -> None:
        report = self.report
        self.assertEqual(report["work_package"], "WP-790")
        self.assertEqual(report["source_checkpoint"]["commit"], "01b05e0")
        self.assertEqual(report["rpcs3"]["repeat_count"], 2)
        self.assertTrue(report["rpcs3"]["all_required_gates_passed"])
        self.assertTrue(report["hardware_handoff"]["requested_now"])
        self.assertFalse(
            report["hardware_package"]["base_package_required_first"]
        )

    def test_historical_implementation_hashes(self) -> None:
        implementation = self.report["implementation"]
        expected = {
            "durable_native_world_marker": (14357, "382a55d5483e6c9229b2b161b0813c64445993f34e9b741d4be5cd3d0ec5ec46"),
            "rpcs3_gate": (16825, "38df38fe11ed9c56d2e3223c79c0c3f7f4dbe935cbe9c74f646fb8b66f2dd99c"),
            "hardware_stage_builder": (4444, "a8683db21de7e2543fa60694b04f63d9e685879858fdfe6e0629ac9d76bd84c6"),
            "hardware_packager": (10221, "bba02ee89cf5165149ffdd7c8eeba66babbbd81baf2aabee20250f8bf713252b"),
            "sfo_template": (754, "15490826ced877291e8a7dc3a19afa685afefc05cb7be8f2eb1c8ce6892d1ed5"),
        }
        for key in (
            "durable_native_world_marker",
            "rpcs3_gate",
            "hardware_stage_builder",
            "hardware_packager",
            "sfo_template",
        ):
            entry = implementation[key]
            path = ROOT / entry["path"]
            self.assertTrue(path.is_file(), key)
            self.assertEqual((entry["bytes"], entry["sha256"]), expected[key], key)

    def test_final_package_and_raw_verification_are_pinned(self) -> None:
        package = self.report["hardware_package"]
        final_package = ROOT / package["path"]
        self.assertEqual(final_package.stat().st_size, package["bytes"])
        self.assertEqual(sha256(final_package), package["sha256"])

        update_root = final_package.parent
        verification_path = update_root / "PACKAGE-VERIFICATION.json"
        contents_path = update_root / "PACKAGE-CONTENTS.txt"
        self.assertEqual(
            sha256(verification_path), package["package_verification_sha256"]
        )
        self.assertEqual(sha256(contents_path), package["package_contents_sha256"])
        verification = json.loads(verification_path.read_text(encoding="utf-8"))
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 359)
        self.assertEqual(verification["directories"], 64)
        self.assertEqual(verification["items"], 423)
        self.assertEqual(
            verification["raw_package_sha256"], package["raw_package_sha256"]
        )
        blocked = [
            line.split("\t", 2)[2]
            for line in contents_path.read_text(encoding="utf-8").splitlines()
            if line.lower().endswith(
                (
                    ".esm",
                    ".esp",
                    ".omwaddon",
                    ".omwgame",
                    ".bsa",
                    ".ba2",
                    ".bik",
                    ".avi",
                    ".mp4",
                    ".mpeg",
                    ".mpg",
                    ".webm",
                    ".wmv",
                    ".rar",
                    ".7z",
                    ".zip",
                )
            )
        ]
        self.assertEqual(blocked, ["/USRDIR/smoke/OpenMWPS3Smoke.omwgame"])

    def test_both_exact_lan_endpoint_runs_have_durable_marker(self) -> None:
        marker = self.report["rpcs3"]["native_world_marker"]
        session = self.report["rpcs3"]["session_marker"]
        for attempt in self.report["rpcs3"]["attempts"]:
            runtime = ROOT / attempt["evidence"]
            result = json.loads((runtime / "result.json").read_text(encoding="utf-8"))
            for key in (
                "session_ready",
                "renderer_handoff_ready",
                "engine_entry_observed",
                "diagnostic_content_loaded",
                "process_alive_after_grace",
                "engine_loop_observed",
                "cell_activation_observed",
                "native_world_active_observed",
                "native_world_marker_file_observed",
                "passed",
            ):
                self.assertTrue(result[key], key)
            self.assertEqual(result["fatal_lines"], 0)
            self.assertEqual(result["elapsed_seconds"], attempt["elapsed_seconds"])
            self.assertEqual(
                (runtime / "guest-native-world-active.txt")
                .read_text(encoding="utf-8")
                .strip(),
                marker,
            )
            self.assertEqual(
                (runtime / "guest-tes3mp-session-marker.txt")
                .read_text(encoding="utf-8")
                .strip(),
                session,
            )
            for name, expected in attempt["evidence_sha256"].items():
                self.assertEqual(sha256(runtime / name), expected, name)

    def test_hardware_document_names_one_package_and_one_launch(self) -> None:
        document = HARDWARE_DOC.read_text(encoding="utf-8")
        package = self.report["hardware_package"]
        self.assertIn(package["path"], document)
        self.assertIn(package["sha256"], document)
        self.assertIn("No base package needs to be installed first", document)
        self.assertIn("select `START GAME` once", document)
        self.assertIn(
            "/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt",
            document,
        )

    def test_physical_result_is_not_preclaimed(self) -> None:
        claims = "\n".join(self.report["claims_not_made"])
        for token in (
            "visibly presented on physical hardware",
            "interactive or playable",
            "post-load gameplay replication",
            "passed on physical PS3 hardware",
            "distributable release",
        ):
            self.assertIn(token, claims)


if __name__ == "__main__":
    unittest.main()
