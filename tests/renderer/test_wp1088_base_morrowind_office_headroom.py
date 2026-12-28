import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGER = ROOT / "tools/stage_owned_base_morrowind_office_headroom_wp1088.py"
REPORT = ROOT / "reports/renderer/wp1088-base-morrowind-office-headroom.json"
RUNNER = ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"


class Wp1088BaseMorrowindHeadroomContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_stager_is_hash_bound_to_wp1086(self) -> None:
        stage = self.report["diagnostic_stage"]
        self.assertEqual(hashlib.sha256(STAGER.read_bytes()).hexdigest(), stage["stager_sha256"])
        self.assertEqual(stage["source_stage_work_package"], "WP-1086")
        self.assertTrue(stage["same_eboot_as_wp1086"])
        self.assertEqual(stage["only_payload_change_from_wp1086"], "USRDIR/openmw/openmw.cfg")
        self.assertIn("WP-1088 input drifted", self.stager)

    def test_only_expansion_registration_is_deferred(self) -> None:
        stage = self.report["diagnostic_stage"]
        self.assertEqual(stage["registered_content"], ["Morrowind.esm"])
        self.assertEqual(stage["registered_archives"], ["Morrowind.bsa"])
        self.assertTrue(stage["expansion_files_still_present_in_owner_storage"])
        self.assertFalse(stage["expansion_support_removed_from_product"])
        self.assertIn('"content=Tribunal.esm"', self.stager)
        self.assertIn('"content=Bloodmoon.esm"', self.stager)

    def test_runner_accepts_exact_wp1088_contract(self) -> None:
        self.assertIn("$wp1088Stage", self.runner)
        self.assertIn("[bool]$stage.base_morrowind_only", self.runner)
        self.assertIn("[bool]$stage.same_eboot_as_wp1086", self.runner)
        self.assertIn("$stage.registered_content[0] -eq 'Morrowind.esm'", self.runner)

    def test_memory_causality_and_route_advance_are_recorded(self) -> None:
        run = self.report["accepted_run"]
        memory = self.report["memory_comparison"]
        self.assertEqual(run["office_cell_reached_count"], 1)
        self.assertEqual(run["std_bad_alloc_count"], 0)
        self.assertEqual(run["cell_enomem_count"], 0)
        self.assertEqual(memory["store_setup_available_bytes"]["base_only_gain"], 15073280)
        self.assertEqual(memory["office_transition_available_bytes"]["base_only_gain"], 15466496)
        self.assertTrue(memory["full_goty_office_static_geometry_bad_alloc_observed"])
        self.assertFalse(memory["base_only_office_static_geometry_bad_alloc_observed"])

    def test_evidence_is_hash_bound(self) -> None:
        run = self.report["accepted_run"]
        evidence = ROOT / run["evidence"]
        self.assertEqual(hashlib.sha256((evidence / "result.json").read_bytes()).hexdigest(), run["result_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "TTY.log").read_bytes()).hexdigest(), run["tty_sha256"])

    def test_visibility_and_product_claims_remain_open(self) -> None:
        self.assertFalse(self.report["frame_evidence"]["capture_is_office_specific"])
        self.assertFalse(self.report["frame_evidence"]["visible_office_claimed"])
        self.assertFalse(self.report["decision"]["base_only_registration_accepted_as_final_product"])
        self.assertFalse(self.report["decision"]["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])
        self.assertFalse(self.report["hardware"]["package_created"])


if __name__ == "__main__":
    unittest.main()
