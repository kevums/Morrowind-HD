from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1018CloudContrastContractAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1018-cloud-contrast-contract-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1018-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.native_shader = (
            ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
        ).read_text(encoding="utf-8")
        cls.openmw_shader = (
            ROOT / "upstream/openmw/files/shaders/compatibility/sky.frag"
        ).read_text(encoding="utf-8")
        cls.openmw_vr_shader = (
            ROOT / "reference/openmw-vr/files/shaders/compatibility/sky.frag"
        ).read_text(encoding="utf-8")

    def test_cloud_shader_contract_matches_both_references(self) -> None:
        contract = self.report["shader_contract"]
        self.assertTrue(contract["native_cloud_equation_semantically_matches_openmw"])
        self.assertTrue(contract["native_cloud_equation_semantically_matches_openmw_vr"])
        self.assertFalse(contract["port_specific_cloud_attenuation_found"])
        self.assertIn("sampled.a * passColor.a * opacity", self.native_shader)
        for shader in (self.openmw_shader, self.openmw_vr_shader):
            self.assertIn("color.a *= passColor.a * opacity", shader)
            self.assertIn("color = mix(vec4(gl_Fog.color.xyz, color.a), color, passColor.a)", shader)

    def test_bound_texture_is_not_empty_or_globally_transparent(self) -> None:
        texture = self.report["source_texture_contract"]
        self.assertEqual(texture["pixels"], 262144)
        self.assertEqual(texture["alpha_nonzero_pixels"], 262144)
        self.assertEqual(texture["alpha_zero_pixels"], 0)
        self.assertEqual(texture["alpha_minimum_byte"], 4)
        self.assertEqual(texture["alpha_maximum_byte"], 254)
        self.assertAlmostEqual(texture["alpha_mean_normalized"], 0.7376181658576516)
        self.assertFalse(texture["globally_transparent_or_empty"])

    def test_global_uniforms_do_not_explain_one_level_contrast(self) -> None:
        draw = self.report["ordinary_draw_contract"]
        finding = self.report["finding"]
        self.assertEqual(draw["sky_opacity"], 1.0)
        self.assertEqual(draw["material_emission"][3], 1.0)
        self.assertEqual(draw["vertex_alpha_maximum"], 1.0)
        self.assertEqual(draw["vertices_with_nonzero_alpha"], 49)
        self.assertTrue(finding["bad_global_texture_alpha_ruled_out"])
        self.assertTrue(finding["zero_sky_opacity_ruled_out"])
        self.assertTrue(finding["dark_material_emission_ruled_out"])
        self.assertFalse(finding["one_level_contrast_explained"])

    def test_no_production_change_is_justified_before_fragment_measurement(self) -> None:
        self.assertFalse(self.report["method"]["production_behavior_changed"])
        self.assertFalse(self.report["finding"]["production_shader_or_blend_change_justified"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1019")
        self.assertIn("sampled texture RGB/alpha", self.report["selected_follow_on"]["objective"])
        self.assertFalse(self.report["selected_follow_on"]["hardware_test_required"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1019")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["visually_correct_clouds"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
