from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CURRENT = ROOT / "reports" / "renderer" / "wp130g-shadow-handoff.json"
PREVIOUS = ROOT / "reports" / "renderer" / "wp130f-live-cull.json"


class ShadowHandoffEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.current = json.loads(CURRENT.read_text(encoding="utf-8"))
        cls.previous = json.loads(PREVIOUS.read_text(encoding="utf-8"))

    def test_every_live_world_draw_reaches_native_packet_boundary(self) -> None:
        capture = self.current
        self.assertEqual(capture["work_package"], "WP-130G")
        self.assertTrue(capture["snapshot_complete"])
        self.assertTrue(capture["extraction"]["passed"])
        self.assertFalse(capture["extraction"]["aborted"])
        self.assertEqual(capture["extraction"]["leaves_rejected"], 0)
        self.assertEqual(capture["extraction"]["draws_emitted"], 721)
        self.assertEqual(capture["finite_shader"]["draws_mapped"], 721)
        self.assertEqual(capture["native_frame"], {"packets": 721, "triangles": 44351})
        self.assertEqual(capture["programs"], {"world_lit": 721})
        self.assertEqual(capture["program_rejections"], {})
        self.assertEqual(capture["resource_rejections"], {})
        self.assertEqual(capture["unknown_programs"], [])

    def test_three_canonical_shadow_slots_are_complete(self) -> None:
        capture = self.current
        shadow = capture["shadow_resolution"]
        self.assertEqual(shadow["binding_count_3"], 721)
        self.assertEqual(shadow["binding_count_0"], 0)
        self.assertEqual(shadow["binding_count_1"], 0)
        self.assertEqual(shadow["binding_count_2"], 0)
        self.assertEqual(shadow["sampler_uniform_mask"], 0b111)
        self.assertEqual(shadow["sampler_value_mask"], 0b111)
        self.assertEqual(shadow["matrix_value_mask"], 0b111)
        self.assertEqual(shadow["published_matrix_mask"], 0b111)
        self.assertEqual(shadow["texture_mask"], 0b111)
        self.assertEqual(capture["texture_units"]["mask_or"], "0xe0000001")
        self.assertEqual(capture["texture_units"]["mask_and"], "0xe0000001")

    def test_host_adoption_is_bounded_and_advances_wp130f(self) -> None:
        frame = self.current["frame_textures"]
        self.assertEqual(frame["adopted"], 1)
        self.assertEqual(frame["lookups"], 721 * 3)
        self.assertEqual(frame["hits"], frame["lookups"])
        self.assertEqual(frame["misses"], 0)

        self.assertEqual(self.previous["native_frame"]["packets"], 0)
        self.assertEqual(self.current["native_frame"]["packets"], 721)
        self.assertEqual(self.current["residency"], self.previous["residency"])


if __name__ == "__main__":
    unittest.main()
