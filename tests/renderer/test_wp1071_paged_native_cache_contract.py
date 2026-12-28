import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1071-paged-native-cache.json"
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1071-ps3-paged-native-resource-cache.patch"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Wp1071PagedNativeCacheContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_paged_result_is_rejected_without_completion_claim(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-1071")
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["retain_paged_native_cache"])
        self.assertTrue(self.report["decision"]["restore_wp1068_embedded_arrays"])

    def test_single_player_priority_and_tes3mp_boundary_are_preserved(self) -> None:
        priority = self.report["priority"]
        self.assertEqual(priority["active_product"], "base Morrowind single-player")
        self.assertTrue(priority["tes3mp_specific_work_parked"])
        self.assertTrue(priority["shared_engine_preserved"])

    def test_exact_rejected_overlay_is_archived(self) -> None:
        implementation = self.report["implementation"]
        self.assertEqual(sha256_file(OVERLAY), implementation["overlay_sha256"])
        text = OVERLAY.read_text(encoding="utf-8")
        self.assertIn("GeometryPageEntries = 128", text)
        self.assertIn("std::make_unique<GeometryEntry[]>", text)
        self.assertIn("std::make_unique<TextureEntry[]>", text)

    def test_capacity_and_world_content_were_not_reduced(self) -> None:
        implementation = self.report["implementation"]
        self.assertEqual(implementation["geometry_capacity"], 4096)
        self.assertEqual(implementation["texture_capacity"], 2048)
        self.assertFalse(implementation["capacity_reduced"])
        self.assertFalse(implementation["world_content_suppressed"])

    def test_stage_and_runtime_hashes_are_exact(self) -> None:
        stage = self.report["stage"]
        stage_root = ROOT / stage["path"]
        self.assertEqual(sha256_file(stage_root / "result.json"), stage["result_sha256"])
        self.assertEqual(
            sha256_file(stage_root / "PAYLOAD-SHA256SUMS"),
            stage["payload_manifest_sha256"],
        )
        for key in ("cold_runtime", "accepted_warm_negative_runtime"):
            runtime = self.report[key]
            evidence = ROOT / runtime["evidence"]
            self.assertEqual(sha256_file(evidence / "result.json"), runtime["result_sha256"])
            self.assertEqual(sha256_file(evidence / "TTY.log"), runtime["tty_sha256"])

    def test_warm_heap_target_did_not_override_safety_or_performance(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["office_available_delta_vs_wp1068_bytes"], 262_144)
        self.assertEqual(warm["office_reclaim_released_bytes"], 262_144)
        self.assertTrue(warm["heap_recovery_gate_passed"])
        self.assertFalse(warm["performance_gate_passed"])
        self.assertFalse(warm["runtime_safety_gate_passed"])
        self.assertEqual(warm["fatal_lines"], 2)

    def test_office_exterior_product_and_hardware_gates_stay_open(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertFalse(warm["office_reached"])
        self.assertFalse(warm["class_choice_reached"])
        self.assertEqual(warm["exterior_activated"], 0)
        self.assertFalse(warm["single_player_product_gate_passed"])
        self.assertFalse(self.report["hardware"]["package_created"])
        self.assertFalse(self.report["hardware"]["test_requested"])
        self.assertFalse(self.report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
