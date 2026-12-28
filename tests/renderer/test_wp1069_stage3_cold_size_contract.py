import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1069-stage3-cold-size.json"
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1069-ps3-selective-cold-size-stage3.patch"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Wp1069Stage3ColdSizeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_result_is_rejected_without_completion_claim(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-1069")
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(
            self.report["decision"][
                "retain_stage3_selective_cold_size_as_active_profile"
            ]
        )
        self.assertTrue(
            self.report["decision"]["return_active_profile_to_wp1068_stage2"]
        )

    def test_single_player_priority_and_tes3mp_boundary_are_preserved(self) -> None:
        priority = self.report["priority"]
        self.assertEqual(priority["active_product"], "base Morrowind single-player")
        self.assertTrue(priority["tes3mp_specific_work_parked"])
        self.assertTrue(priority["shared_engine_preserved"])

    def test_static_recovery_exceeded_target(self) -> None:
        image = self.report["static_image"]
        self.assertEqual(image["loaded_bytes_recovered_from_wp1068"], 480_144)
        self.assertGreaterEqual(
            image["loaded_bytes_recovered_from_wp1068"],
            image["required_recovery_bytes"],
        )
        self.assertEqual(image["static_margin_over_requirement_bytes"], 218_000)

    def test_overlay_is_exact_rejected_experiment(self) -> None:
        profile = self.report["build_profile"]
        self.assertEqual(sha256_file(OVERLAY), profile["overlay_sha256"])
        text = OVERLAY.read_text(encoding="utf-8")
        self.assertIn("OPENMW_PS3_SELECTIVE_COLD_SIZE_STAGE3", text)
        self.assertIn("requires stage two", text)

    def test_cell_image_passed_static_abi_gates(self) -> None:
        image = self.report["cell_image"]
        self.assertEqual(image["linked_imports"], 585)
        self.assertEqual(image["inline_savres_helper_branches"], 0)
        self.assertEqual(image["tes3mp_session_symbols"], 0)

    def test_warm_cadence_passed_but_runtime_safety_failed(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertTrue(warm["performance_gate_passed"])
        self.assertGreaterEqual(
            warm["simulation_fps_average"], warm["minimum_release_performance_fps"]
        )
        self.assertEqual(warm["std_bad_alloc_count"], 33)
        self.assertEqual(warm["cell_enomem_lines"], 3)
        self.assertEqual(warm["fatal_lines"], 2)

    def test_smaller_image_did_not_improve_office_heap(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["office_available_delta_vs_wp1068_bytes"], -65_536)
        self.assertFalse(warm["runtime_memory_gate_passed"])
        self.assertFalse(warm["office_reached"])
        self.assertFalse(warm["class_choice_reached"])

    def test_product_hardware_and_exterior_gates_remain_open(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["exterior_activated"], 0)
        self.assertEqual(warm["exterior_dormant_references"], 296)
        self.assertFalse(warm["single_player_product_gate_passed"])
        self.assertFalse(self.report["hardware"]["package_created"])
        self.assertFalse(self.report["hardware"]["test_requested"])
        self.assertFalse(self.report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
