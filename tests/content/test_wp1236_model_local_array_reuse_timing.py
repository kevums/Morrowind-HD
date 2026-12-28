import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1236-ps3-model-local-array-reuse-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-model-local-array-reuse-timing-wp1236.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-model-local-array-reuse-timing-nativepack-wp1236.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-model-local-array-reuse-timing-rpcs3-wp1236.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-model-local-array-reuse-timing-rpcs3-wp1236.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1236-model-local-array-reuse-timing.json").read_text(encoding="utf-8"))


class ModelLocalArrayReuseTimingTests(unittest.TestCase):
    def test_probe_confirms_exact_bytes_not_hash_only(self):
        self.assertIn("previous->size() == values.size()", PATCH)
        self.assertIn("std::memcmp", PATCH)
        self.assertIn("values.size() * sizeof(T)", PATCH)

    def test_probe_keeps_semantics_in_separate_caches(self):
        for marker in (
            "mPs3UniqueVertexArrays",
            "mPs3UniqueNormalArrays",
            "mPs3UniqueColorArrays",
            "mPs3UniqueUvArrays",
        ):
            self.assertIn(marker, PATCH)

    def test_probe_is_ps3_only_and_does_not_share_production_arrays(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertNotIn("geometry->setVertexArray(mPs3", PATCH)
        self.assertNotIn("geometry->setTexCoordArray(textureStage, mPs3", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())

    def test_build_layers_only_required_probe_and_excludes_retired_candidates(self):
        self.assertIn("wp1228_applied", BUILD)
        self.assertIn("wp1236_applied", BUILD)
        self.assertIn("uv_bindings=%u uv_arrays=%u uv_reuses=%u", BUILD)
        self.assertIn("geometry_primitive_us=%llu", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("e38a1a77c276efd26d922fb527bc77b44dc98f0421c13d52156c8152df42d868", PACKAGE)
        self.assertIn("280cf8", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_runtime_requires_complete_population_and_correctness(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$sums.vertex_seen_sum -eq 184", RUN)
        self.assertIn("$sums.color_seen_sum -eq 110", RUN)
        self.assertIn("$correctnessGate -and $coverageGate", RUN)

    def test_report_rejects_low_material_reuse(self):
        self.assertEqual(REPORT["decision"], "do_not_implement_low_material_reuse")
        reuse = REPORT["byte_identical_reuse"]
        self.assertEqual(reuse["total_arrays"], 113)
        self.assertEqual(reuse["total_bytes"], 16928)
        self.assertEqual(reuse["source_byte_percent"], 3.20)
        self.assertFalse(REPORT["production_candidate_created"])

    def test_report_preserves_correctness_and_measurement_boundary(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("not an absolute performance benchmark", REPORT["measurement_boundary"])

    def test_hardware_record_correctly_names_first_cursor_package(self):
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
