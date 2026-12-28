import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1068-stage2-cold-size.json"
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1068-ps3-selective-cold-size-stage2.patch"
)
STAGER = ROOT / "tools/stage_owned_goty_stage2_cold_size_wp1068.py"
RUNNER = ROOT / "scripts/run-owned-goty-stage2-cold-size-rpcs3-wp1068.ps1"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1068.sh"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Wp1068Stage2ColdSizeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_report_is_explicitly_negative_for_completion(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-1068")
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(
            self.report["decision"]["adopt_as_complete_shipping_profile"]
        )

    def test_single_player_priority_and_tes3mp_boundary_are_preserved(self) -> None:
        priority = self.report["priority"]
        self.assertEqual(priority["active_product"], "base Morrowind single-player")
        self.assertTrue(priority["tes3mp_specific_work_parked"])
        self.assertTrue(priority["shared_engine_preserved"])

    def test_stage2_static_recovery_exceeds_the_declared_boundary(self) -> None:
        image = self.report["static_image"]
        self.assertEqual(image["wp1068_loaded_bytes"], 57_404_792)
        self.assertEqual(image["loaded_bytes_recovered_from_wp1067"], 2_706_128)
        self.assertGreaterEqual(
            image["loaded_bytes_recovered_from_wp1067"],
            image["required_recovery_bytes"],
        )
        self.assertEqual(image["static_margin_over_requirement_bytes"], 84_688)

    def test_hot_paths_remain_release_optimized(self) -> None:
        profile = self.report["build_profile"]
        self.assertEqual(profile["stage1_translation_units"], 57)
        self.assertEqual(profile["stage2_translation_units"], 310)
        self.assertEqual(profile["total_size_optimized_translation_units"], 367)
        self.assertEqual(
            len(profile["representative_hot_translation_units_release_o3_without_os"]),
            6,
        )

    def test_overlay_hash_and_stage2_guards_are_exact(self) -> None:
        profile = self.report["build_profile"]
        self.assertEqual(sha256_file(OVERLAY), profile["overlay_sha256"])
        text = OVERLAY.read_text(encoding="utf-8")
        self.assertIn("OPENMW_PS3_SELECTIVE_COLD_SIZE_STAGE2", text)
        self.assertIn("requires stage one", text)
        self.assertIn("mwgui/(hud|postprocessorhud|loadingscreen|windowmanagerimp)", text)

    def test_cell_image_passed_static_safety_gates(self) -> None:
        image = self.report["cell_image"]
        self.assertEqual(image["linked_imports"], 585)
        self.assertEqual(image["inline_savres_helper_branches"], 0)
        self.assertEqual(image["tes3mp_session_symbols"], 0)
        self.assertEqual(
            image["eboot_sha256"],
            "3f4a5c23e16474efc5b3bd175b999d026709b7f32e688fa16ddc7369b0676ff5",
        )

    def test_warm_runtime_passed_performance_but_failed_memory(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertTrue(warm["performance_gate_passed"])
        self.assertGreaterEqual(
            warm["simulation_fps_average"], warm["minimum_release_performance_fps"]
        )
        self.assertEqual(warm["std_bad_alloc_count"], 4)
        self.assertEqual(warm["cell_enomem_lines"], 3)
        self.assertFalse(warm["runtime_memory_gate_passed"])

    def test_office_failure_is_localized_and_not_overstated(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertTrue(warm["route_preserved_through_customs_door_press"])
        self.assertTrue(warm["office_load_started"])
        self.assertFalse(warm["office_reached"])
        self.assertFalse(warm["class_choice_reached"])
        self.assertEqual(warm["shortfall_vs_wp1064_office_reaching_run_bytes"], 131_072)

    def test_exterior_and_product_gates_remain_open(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["exterior_activated"], 0)
        self.assertEqual(warm["exterior_dormant_references"], 296)
        self.assertFalse(warm["single_player_product_gate_passed"])
        self.assertFalse(self.report["open_gates"]["product_complete"])

    def test_diagnostic_tools_exist_and_hardware_was_not_requested(self) -> None:
        for path in (STAGER, RUNNER, PACKAGER):
            self.assertTrue(path.is_file(), path)
        hardware = self.report["hardware"]
        self.assertFalse(hardware["physical_ps3_evidence"])
        self.assertFalse(hardware["package_created"])
        self.assertFalse(hardware["test_requested"])


if __name__ == "__main__":
    unittest.main()
