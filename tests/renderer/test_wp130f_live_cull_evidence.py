from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130f-live-cull.json"


class LiveCullEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.capture = json.loads(EVIDENCE.read_text(encoding="utf-8"))

    def test_complete_live_world_bin_extraction(self) -> None:
        capture = self.capture
        self.assertEqual(capture["schema_version"], 1)
        self.assertEqual(capture["work_package"], "WP-130F")
        self.assertEqual(capture["capture_kind"], "live_openmw_named_world_bin")
        self.assertTrue(capture["snapshot_complete"])

        extraction = capture["extraction"]
        self.assertTrue(extraction["passed"])
        self.assertFalse(extraction["aborted"])
        self.assertEqual(extraction["leaves_visited"], 721)
        self.assertEqual(extraction["leaves_rejected"], 0)
        self.assertEqual(extraction["draws_emitted"], extraction["leaves_visited"])

    def test_finite_shader_and_residency_boundary(self) -> None:
        capture = self.capture
        finite = capture["finite_shader"]
        self.assertEqual(finite["draws_visited"], 721)
        self.assertEqual(finite["draws_mapped"], finite["draws_visited"])
        self.assertEqual(finite["draws_skipped"], 0)
        self.assertEqual(capture["programs"], {"world_lit": 721})
        self.assertEqual(capture["unknown_programs"], [])
        self.assertEqual(capture["program_rejections"], {})

        residency = capture["residency"]
        self.assertEqual(residency["geometry_count"], 284)
        self.assertEqual(residency["texture_count"], 100)
        self.assertEqual(
            residency["geometry_bytes"],
            residency["uploaded_vertex_bytes"] + residency["uploaded_index_bytes"],
        )
        self.assertEqual(residency["texture_bytes"], residency["uploaded_texture_bytes"])

    def test_shadow_handoff_is_the_explicit_submit_gate(self) -> None:
        capture = self.capture
        texture_units = capture["texture_units"]
        self.assertEqual(texture_units["draws"], 721)
        self.assertEqual(texture_units["draws_with_auxiliary"], texture_units["draws"])
        self.assertEqual(texture_units["mask_or"], "0xe0000001")
        self.assertEqual(texture_units["mask_and"], "0xe0000001")
        self.assertEqual(
            capture["resource_rejections"], {"unsupported_auxiliary_textures": 721}
        )
        self.assertEqual(capture["native_frame"], {"packets": 0, "triangles": 0})

        cache = capture["program_cache"]
        self.assertEqual(cache["entries"], 1)
        self.assertEqual(cache["misses"], 1)
        self.assertEqual(cache["hits"], 720)
        self.assertEqual(cache["rejected"], 0)


if __name__ == "__main__":
    unittest.main()
