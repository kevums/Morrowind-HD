from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import build_nif_scene_fixture as fixture  # noqa: E402


def make_shape(name: str = "test_shape") -> dict:
    return {
        "name": name,
        "renderable": True,
        "vertices": [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
        "normals": [[0.0, 0.0, 1.0]] * 3,
        "uvs": [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]],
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
            "emissive": [0.0, 0.0, 0.0, 1.0],
            "shininess": 0.0,
            "alpha": 1.0,
        },
    }


class NifSceneFixtureTest(unittest.TestCase):
    def test_supported_shape_becomes_global_index_record(self) -> None:
        shapes, vertices, indices = fixture.build_arrays(
            {"shapes": [make_shape()]}, {"textures/test.dds": 0}, "0" * 64
        )
        self.assertEqual(len(shapes), 1)
        self.assertEqual(len(vertices), 3)
        self.assertEqual(indices, [0, 1, 2])
        self.assertEqual(shapes[0]["depth_compare"], 1)

    def test_unsupported_resolved_state_fails_closed(self) -> None:
        changes = (
            ("depth_test", False),
            ("depth_write", False),
            ("depth_function", 0),
            ("texture_apply_mode", 0),
            ("alpha_test", True),
            ("alpha_threshold", 128),
        )
        for field, value in changes:
            with self.subTest(field=field):
                shape = make_shape()
                shape[field] = value
                with self.assertRaises(ValueError):
                    fixture.build_arrays(
                        {"shapes": [shape]}, {"textures/test.dds": 0}, "0" * 64
                    )

        shape = make_shape()
        shape["material"]["alpha"] = 0.5
        with self.assertRaises(ValueError):
            fixture.build_arrays(
                {"shapes": [shape]}, {"textures/test.dds": 0}, "0" * 64
            )

    def test_mixed_material_batch_fails_closed(self) -> None:
        first = make_shape("first")
        second = copy.deepcopy(first)
        second["name"] = "second"
        second["material"]["diffuse"] = [0.5, 0.5, 0.5]
        with self.assertRaisesRegex(ValueError, "one shared opaque material"):
            fixture.build_arrays(
                {"shapes": [first, second]}, {"textures/test.dds": 0}, "0" * 64
            )


if __name__ == "__main__":
    unittest.main()
