from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1048Tes3mpCompactQuaternionKeysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1048-tes3mp-compact-quaternion-keys.json"
            ).read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1048-owned-goty-tes3mp-compact-quaternion-keys-rpcs3-v1/result.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1048-product-requirements-audit.json").read_text()
        )

    def test_formal_verifier_accepts_two_hash_pinned_runs(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 13)
        self.assertEqual(self.report["checks_total"], 13)
        self.assertEqual(len(self.report["runs"]), 2)
        self.assertTrue(all(run["passed"] for run in self.report["runs"]))
        self.assertEqual(
            [run["actor_draws_submitted"] for run in self.report["runs"]],
            [21, 21],
        )

    def test_stage_diff_is_only_the_compact_image(self) -> None:
        self.assertEqual(self.stage["source_work_package"], "WP-1047")
        self.assertEqual(
            self.stage["only_payload_change_from_wp1047"],
            "replace USRDIR/EBOOT.BIN",
        )
        self.assertEqual(self.stage["source_files"], self.stage["stage_files"])
        self.assertTrue(self.stage["production_behavior_changed"])
        self.assertTrue(self.stage["wp1047_trace_retained"])

    def test_layout_is_halved_without_discarding_source_precision(self) -> None:
        representation = self.report["representation"]
        self.assertEqual(representation["key_element_bytes_before"], 40)
        self.assertEqual(representation["key_element_bytes_after"], 20)
        self.assertEqual(representation["payload_bytes_before"], 199760)
        self.assertEqual(representation["payload_bytes_after"], 99880)
        self.assertTrue(representation["source_precision_preserved"])
        overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp1048-ps3-compact-quaternion-keys.patch"
        ).read_text()
        self.assertIn("static_assert(sizeof(Ps3CompactQuat) == 16);", overlay)
        self.assertIn(
            "static_assert(sizeof(std::pair<float, KeyT<osg::Quat>>) == 20);",
            overlay,
        )
        self.assertIn("return osg::Quat(mX, mY, mZ, mW);", overlay)

    def test_both_exterior_actor_lifecycles_reach_rsx(self) -> None:
        for run in self.report["runs"]:
            self.assertEqual(run["actor_draws_submitted"], 21)
            self.assertEqual(run["actor_updated_draws_submitted"], 21)
            self.assertGreater(run["actor_interpolated_frames"], 0)
            self.assertEqual(run["minimum_available_bytes"], 4694016)

    def test_failure_is_removed_without_overclaiming_pixels_or_hardware(self) -> None:
        claims = self.report["claims"]
        self.assertTrue(
            claims["tes3mp_current_image_exterior_actor_native_submission_repaired"]
        )
        self.assertFalse(claims["tes3mp_current_image_exterior_actor_pixel_visible"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["physical_ps3_evidence"])

    def test_next_clean_image_regresses_both_shared_engine_modes(self) -> None:
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1049")
        self.assertEqual(
            self.audit["next_work"]["separate_runtime_gates"],
            ["single-player-visible-world", "tes3mp-exterior-actor-lifecycle"],
        )
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])


if __name__ == "__main__":
    unittest.main()
