import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1280-osg-array-constructor-codegen.json").read_text(
        encoding="utf-8"
    )
)


class Wp1280OsgArrayConstructorCodegenTests(unittest.TestCase):
    def test_audit_is_bound_to_the_exact_wp1277_production_elf(self):
        identity = REPORT["production_identity"]
        self.assertEqual(
            identity["raw_elf_sha256"],
            "2dce40667b08a94bcc265f5eacb85f848bcf397cc67bab228dd0609698d9102d",
        )
        self.assertEqual(
            identity["linked_elf_sha256"],
            "a3c506d415f9e87f982feea354797ccc087a6ff3c467cd79bf11ce364a33f991",
        )
        self.assertEqual(identity["compiler_family"], "GCC 13 PPU")

    def test_vec2_and_vec3_are_already_direct_memcpy(self):
        generated = REPORT["generated_code"]
        for array_type in ("vec2", "vec3"):
            evidence = generated[array_type]
            self.assertIn("memcpy", evidence["result"])
            self.assertRegex(evidence["memcpy_call_address"], r"^0x[0-9a-f]+$")
            self.assertRegex(evidence["vector_allocate_call_address"], r"^0x[0-9a-f]+$")
        self.assertEqual(generated["vec2"]["bytes_per_element"], 8)
        self.assertEqual(generated["vec3"]["bytes_per_element"], 12)

    def test_vec4_color_is_the_only_scalar_array_copy(self):
        color = REPORT["generated_code"]["vec4_color_inlined"]
        self.assertIn("scalar", color["result"])
        self.assertEqual(color["bytes_per_element"], 16)
        self.assertEqual(color["scalar_copy_loop_address"], "0x1617800")

    def test_measured_boundary_reconciles_exactly(self):
        corpus = REPORT["measured_corpus_boundary"]
        self.assertEqual(
            corpus["vec2_vec3_arrays_already_memcpy"]
            + corpus["vec4_color_arrays_scalar_loop"],
            corpus["arrays"],
        )
        self.assertEqual(
            corpus["vec2_vec3_bytes_already_memcpy"]
            + corpus["vec4_color_bytes_scalar_loop"],
            corpus["source_bytes"],
        )
        self.assertEqual(corpus["minimum_array_related_dynamic_allocations"], 1324)

    def test_redundant_candidate_is_rejected_without_production_or_package_change(self):
        self.assertEqual(
            REPORT["decision"],
            "do_not_implement_redundant_vec2_vec3_bulk_copy_profile_color_and_allocation_overhead_next",
        )
        self.assertFalse(REPORT["production_policy_changed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertEqual(REPORT["pending_hardware_checkpoint"], "WP1279 v2.29")

    def test_next_measurement_keeps_corpus_and_runtime_gates(self):
        next_measurement = REPORT["next_measurement"]
        self.assertEqual(next_measurement["required_buckets_bytes"], [256, 2048])
        self.assertEqual(
            next_measurement["required_types"], ["vertex", "normal", "color", "uv"]
        )
        gates = " ".join(next_measurement["required_corpus_gates"])
        for required in ("42", "184", "662", "529584", "108", "water", "stereo"):
            self.assertIn(required, gates)


if __name__ == "__main__":
    unittest.main()
