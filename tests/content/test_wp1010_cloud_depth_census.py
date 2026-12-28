from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1010CloudDepthCensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1010-pre-cloud-depth-surface-census.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1010-cloud-depth-census-rpcs3-0001/cloud-depth-census-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1010-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")

    def test_full_and_cloud_band_depth_surfaces_are_max_clear(self) -> None:
        surface = self.report["depth_surface"]
        self.assertEqual(surface["pixels"], 921600)
        self.assertEqual(surface["clear_pixels"], 921600)
        self.assertEqual(surface["minimum_depth24"], "ffffff")
        self.assertEqual(surface["maximum_depth24"], "ffffff")
        band = self.report["wp1008_changed_band"]
        self.assertEqual(band["pixels"], 341760)
        self.assertEqual(band["clear_pixels"], 341760)
        self.assertEqual(band["nonclear_pixels"], 0)

    def test_projected_source_lequal_depth_should_pass(self) -> None:
        projected = self.report["projected_cloud"]
        self.assertEqual(projected["vertices"], 65)
        self.assertEqual(projected["finite_vertices"], 65)
        self.assertEqual(projected["positive_w_vertices"], 32)
        self.assertGreaterEqual(projected["window_depth_minimum"], 0.0)
        self.assertLessEqual(projected["window_depth_maximum"], 1.0)
        self.assertTrue(projected["source_lequal_should_pass_max_clear"])
        self.assertFalse(self.report["finding"]["prior_depth_writes_occlude_clouds"])

    def test_runtime_and_release_disabled_boundary_are_formally_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 11)
        self.assertEqual(self.formal["checks_total"], 11)
        self.assertEqual(
            self.formal["classification"],
            "source_lequal_should_pass_clear_depth_but_rsx_rejects",
        )
        self.assertIn("wp1010-cloud-depth-census.enabled", self.backend)
        self.assertIn("captureWp1010DepthCensus", self.backend)
        self.assertIn("WP-1010", self.runner)
        self.assertIn("cloud-depth-census.txt", self.runner)

    def test_cell_image_and_ordinary_route_are_accepted(self) -> None:
        artifact = self.report["native_artifact"]
        self.assertEqual(
            artifact["linked_elf_sha256"],
            "7c09bb1f3f8fcd5845854ed73569c1bb87412da6c7389d443ace17b3fe6552db",
        )
        self.assertEqual(
            artifact["eboot_sha256"],
            "8edb4ddb512adca740a2fd2779897d221c087de11ad7fcad1fc65020f3a8241b",
        )
        self.assertEqual(self.report["validation"]["cell_imports"], "640/640 nonzero")
        self.assertEqual(self.report["run"]["destination_grid"], [16, 4])
        self.assertEqual(self.report["run"]["fatal_lines"], 0)
        self.assertEqual(self.report["run"]["cell_enomem_lines"], 0)

    def test_product_and_hardware_boundaries_stay_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1011")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
