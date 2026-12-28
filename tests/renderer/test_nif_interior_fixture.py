from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import build_nif_interior_fixture as fixture  # noqa: E402
from build_nif_scene_fixture import Texture  # noqa: E402


def make_shape(name: str = "shape") -> dict:
    return {
        "name": name,
        "renderable": True,
        "vertices": [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
        "normals": [[0.0, 0.0, 1.0]] * 3,
        "uvs": [[-0.25, 0.0], [1.25, 0.0], [0.0, 1.0]],
        "colors": [[1.0, 1.0, 1.0, 1.0]] * 3,
        "triangles": [[0, 1, 2]],
        "texture_candidate": "textures/test.dds",
        "alpha_test": False,
        "alpha_threshold": 0,
        "depth_test": True,
        "depth_write": True,
        "depth_function": 3,
        "texture_apply_mode": 2,
        "material": {
            "ambient": [1.0, 1.0, 1.0],
            "diffuse": [1.0, 1.0, 1.0],
            "specular": [0.0, 0.0, 0.0],
            "emissive": [0.0, 0.0, 0.0, 0.0],
            "shininess": 0.0,
            "alpha": 1.0,
        },
    }


class NifInteriorFixtureTest(unittest.TestCase):
    def test_static_rotation_matches_openmw_negative_axes(self) -> None:
        matrix = fixture.rotation_matrix([0.0, 0.0, 90.0])
        transformed = matrix @ np.asarray([0.0, 1.0, 0.0])
        np.testing.assert_allclose(transformed, [1.0, 0.0, 0.0], atol=1e-7)

    def test_material_outlier_is_counted_as_excluded(self) -> None:
        first = make_shape("first")
        second = copy.deepcopy(first)
        second["name"] = "second"
        second["material"]["ambient"] = [0.1, 0.1, 0.1]
        document = {
            "summary": {"source_shapes": 2, "rendered_shapes": 2, "excluded_shapes": 0},
            "shapes": [first, second],
        }
        scene = {
            "instances": [
                {
                    "id": "placed",
                    "model": "model",
                    "position": [0.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                }
            ]
        }
        documents = {"model": {"document": document}}
        shapes, _, _, _, totals = fixture.build_scene_arrays(
            scene, documents, {"textures/test.dds": 0}, "0" * 64
        )
        self.assertEqual(len(shapes), 1)
        self.assertEqual(totals, {"source_shapes": 2, "rendered_shapes": 1, "excluded_shapes": 1})

    def test_repeat_atlas_subdivides_cross_tile_triangle(self) -> None:
        source_shape = make_shape()
        scene = {
            "instances": [
                {
                    "id": "placed",
                    "model": "model",
                    "position": [0.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                }
            ]
        }
        documents = {
            "model": {
                "document": {
                    "summary": {"source_shapes": 1, "rendered_shapes": 1, "excluded_shapes": 0},
                    "shapes": [source_shape],
                }
            }
        }
        shapes, _, vertices, _, _ = fixture.build_scene_arrays(
            scene, documents, {"textures/test.dds": 0}, "0" * 64
        )
        texture = Texture(
            "textures/test.dds", Path(), np.full((2, 2, 4), 255, dtype=np.uint8), 0
        )
        atlas_shapes, batches, atlas_vertices, atlas_indices, atlas, _ = fixture.build_repeat_atlas(
            shapes, vertices, [texture], maximum_width=16
        )
        self.assertGreater(len(atlas_vertices), 3)
        self.assertEqual(atlas_indices, list(range(len(atlas_vertices))))
        self.assertEqual(len(atlas_shapes), 1)
        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0]["vertex_count"], len(atlas_vertices))
        self.assertEqual(atlas.width, 16)
        self.assertTrue(all(0.0 <= vertex[7] <= 1.0 for vertex in atlas_vertices))
        self.assertTrue(all(0.0 <= vertex[8] <= 1.0 for vertex in atlas_vertices))


if __name__ == "__main__":
    unittest.main()
