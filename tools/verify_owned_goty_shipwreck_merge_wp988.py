#!/usr/bin/env python3
"""Verify WP988's owner-only shipwreck merge and transform-chain attribution."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / ".cache/wp988-nif-candidates/ex_de_shipwreck-schema2.json"
DEFAULT_NIF = (
    ROOT / ".cache/wp988-owner-bsa/Morrowind/meshes/x/ex_de_shipwreck.nif"
)
DEFAULT_BSA = ROOT.parent / "Morrowind/Data Files/Morrowind.bsa"
DEFAULT_IDENTITY_TRACE = (
    ROOT / "reports/runtime/wp986-identity-overlay-rpcs3-0003/identity-overlay.txt"
)
DEFAULT_CONTROL_TRACE = (
    ROOT
    / "reports/runtime/wp987-dominant-shape-control-rpcs3-0002/"
    "dominant-shape-suppression.txt"
)
DEFAULT_SUPPRESSED_TRACE = (
    ROOT
    / "reports/runtime/wp987-dominant-shape-suppressed-rpcs3-0003/"
    "dominant-shape-suppression.txt"
)
DEFAULT_GUARDS = (
    ROOT
    / "reports/runtime/wp986-identity-overlay-rpcs3-0003/"
    "post-door-all-negative-w-guard.txt",
    ROOT
    / "reports/runtime/wp987-dominant-shape-control-rpcs3-0002/"
    "post-door-all-negative-w-guard.txt",
    ROOT
    / "reports/runtime/wp987-dominant-shape-suppressed-rpcs3-0003/"
    "post-door-all-negative-w-guard.txt",
)
EXPECTED_BSA_SHA256 = (
    "3dcd5e6bfa08245521a53374bf733ee5c920df49103898a15aa31144ad64cf48"
)
EXPECTED_NIF_SHA256 = (
    "6a513c6c14b3e6be472d52d1710edefee48edf891be999d75875a02cf06cd7bc"
)
TARGET_TEXTURE = "textures/tx_wood_wethered.dds"
TARGET_TEXTURE_REFERENCE = "Tx_wood_wethered.tga"
TARGET_VERTICES = 3004
TARGET_TRIANGLES = 2509
TARGET_INDICES = TARGET_TRIANGLES * 3
EXPECTED_SHAPES = (
    (26, 6, "Tri Ex_De_Railing_01 0", 45, 62, 25),
    (37, 8, "Tri Ex_De_Railing_02 0", 61, 62, 36),
    (42, 10, "Tri Ex_De_Railing_04 0", 45, 62, 41),
    (47, 12, "Tri Ex_De_Railing_05 0", 49, 68, 46),
    (52, 14, "Tri Ex_De_Railing_06 0", 45, 64, 51),
    (63, 17, "Tri trapdoorbase 0", 92, 64, 62),
    (67, 18, "Tri rib08 0", 124, 108, 66),
    (71, 19, "Tri rib04 0", 124, 108, 70),
    (74, 20, "Tri rib02 0", 134, 110, 73),
    (77, 21, "Tri rib03 0", 124, 108, 76),
    (80, 22, "Tri rib05 0", 126, 108, 79),
    (83, 23, "Tri rib06 0", 126, 108, 82),
    (86, 24, "Tri rib10 0", 126, 108, 85),
    (89, 25, "Tri rib09 0", 126, 108, 88),
    (92, 26, "Tri rib07 0", 124, 108, 91),
    (95, 27, "Tri rib01 0", 124, 108, 94),
    (98, 28, "Tri bottom_railing01 0", 908, 520, 97),
    (116, 32, "Tri newcabin 1", 409, 471, 110),
    (130, 36, "Tri mast 0", 92, 54, 129),
)
EXPECTED_BOUNDS = {
    "min": [-287.648682, -1022.66663, -237.36145],
    "max": [288.836761, 1067.69629, 536.781372],
}
IDENTITY_PREFIX = "OPENMW_PS3_WP986_IDENTITY_OVERLAY_CPU "
TARGET_PREFIX = "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_TARGET "
GUARD_PREFIX = "OPENMW_PS3_WP983_POST_DOOR_ALL_NEGATIVE_W_GUARD "


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_record(line: str, prefix: str) -> dict[str, str]:
    if not line.startswith(prefix):
        raise ValueError(f"record does not start with {prefix!r}")
    result: dict[str, str] = {}
    for token in line[len(prefix) :].split():
        key, separator, value = token.partition("=")
        if not separator or not key or not value or key in result:
            raise ValueError(f"malformed trace token: {token!r}")
        result[key] = value
    return result


def records(path: Path, prefix: str) -> list[dict[str, str]]:
    return [
        parse_record(line, prefix)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(prefix)
    ]


def matmul(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
    return [
        [sum(left[row][k] * right[k][column] for k in range(3)) for column in range(3)]
        for row in range(3)
    ]


def matvec(matrix: list[list[float]], vector: list[float]) -> list[float]:
    return [sum(matrix[row][column] * vector[column] for column in range(3)) for row in range(3)]


def identity_transform() -> dict[str, Any]:
    return {
        "translation": [0.0, 0.0, 0.0],
        "rotation_rows": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        "scale": 1.0,
    }


def compose(parent: dict[str, Any], child: dict[str, Any]) -> dict[str, Any]:
    parent_rotation = parent["rotation_rows"]
    child_rotation = child["rotation_rows"]
    translated = matvec(
        parent_rotation,
        [float(value) * float(parent["scale"]) for value in child["translation"]],
    )
    return {
        "translation": [
            float(parent["translation"][axis]) + translated[axis] for axis in range(3)
        ],
        "rotation_rows": matmul(parent_rotation, child_rotation),
        "scale": float(parent["scale"]) * float(child["scale"]),
    }


def transform_values(transform: dict[str, Any]) -> list[float]:
    return [
        *[float(value) for value in transform["translation"]],
        *[float(value) for row in transform["rotation_rows"] for value in row],
        float(transform["scale"]),
    ]


def transforms_close(left: dict[str, Any], right: dict[str, Any], tolerance: float = 2e-4) -> bool:
    return all(
        math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance)
        for a, b in zip(transform_values(left), transform_values(right), strict=True)
    )


def is_identity(transform: dict[str, Any]) -> bool:
    return transforms_close(transform, identity_transform(), tolerance=1e-5)


def source_contract() -> tuple[bool, dict[str, bool]]:
    exporter = (ROOT / "tools/nif_content_exporter/main.cpp").read_text(encoding="utf-8")
    loader = (ROOT / "upstream/openmw/components/nifosg/nifloader.cpp").read_text(
        encoding="utf-8"
    )
    manager = (
        ROOT / "upstream/openmw/components/resource/scenemanager.cpp"
    ).read_text(encoding="utf-8")
    optimizer = (
        ROOT / "upstream/openmw/components/sceneutil/optimizer.cpp"
    ).read_text(encoding="utf-8")
    bridge = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp").read_text(
        encoding="utf-8"
    )
    lowering = (ROOT / "platform/ps3/osg/OsgResourceLowering.cpp").read_text(
        encoding="utf-8"
    )
    details = {
        "exporter_schema2_and_chain": all(
            token in exporter
            for token in (
                r'\"ancestor_chain_order\":\"root_to_parent\"',
                "result.globalTransform = globalTransform(nif, shape)",
                'output << "\\\"schema\\\":2',
            )
        ),
        "nif_loader_creates_matrix_transform": (
            "new NifOsg::MatrixTransform(nifNode->mTransform)" in loader
        ),
        "default_optimization_enables_flatten_remove_merge": all(
            token in manager
            for token in (
                "Optimizer::FLATTEN_STATIC_TRANSFORMS",
                "Optimizer::REMOVE_REDUNDANT_NODES",
                "Optimizer::MERGE_GEOMETRY",
            )
        ),
        "optimizer_order_is_flatten_then_remove_then_merge": (
            optimizer.index("if (options & FLATTEN_STATIC_TRANSFORMS)")
            < optimizer.index("if (options & REMOVE_REDUNDANT_NODES)")
            < optimizer.index("if (options & MERGE_GEOMETRY)")
        ),
        "flatten_bakes_drawable_attributes": all(
            token in optimizer
            for token in (
                "osgUtil::TransformAttributeFunctor tf(matrix)",
                "drawable->accept(tf)",
                "mgv.setTargetMaximumNumberOfVertices(1000000)",
                "mergeGeometry(*lhs, **ditr, sizes)",
                "(*primItr)->offsetIndices(base)",
            )
        ),
        "bridge_uses_leaf_projection_and_modelview": all(
            token in bridge
            for token in (
                "copyMatrix(*leaf._projection, draw.projection)",
                "copyMatrix(*leaf._modelview, draw.modelView)",
                "destination[row * 4 + column] = source(column, row)",
            )
        ),
        "lowering_copies_optimized_positions_without_extra_nif_transform": (
            "const osg::Vec3& position = (*draw.positions)[index]" in lowering
            and "vertex.position[0] = position.x()" in lowering
            and "vertex.position[1] = position.y()" in lowering
            and "vertex.position[2] = position.z()" in lowering
        ),
    }
    return all(details.values()), details


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, default=DEFAULT_EXPORT)
    parser.add_argument("--nif", type=Path, default=DEFAULT_NIF)
    parser.add_argument("--bsa", type=Path, default=DEFAULT_BSA)
    parser.add_argument("--identity-trace", type=Path, default=DEFAULT_IDENTITY_TRACE)
    parser.add_argument("--control-trace", type=Path, default=DEFAULT_CONTROL_TRACE)
    parser.add_argument("--suppressed-trace", type=Path, default=DEFAULT_SUPPRESSED_TRACE)
    parser.add_argument("--guard", type=Path, action="append")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    document = json.loads(args.export.read_text(encoding="utf-8"))
    target = [
        shape
        for shape in document["shapes"]
        if shape["renderable"] and shape["texture_candidate"] == TARGET_TEXTURE
    ]
    actual_shapes = tuple(
        (
            int(shape["block_id"]),
            int(shape["traversal_ordinal"]),
            str(shape["name"]),
            len(shape["vertices"]),
            len(shape["triangles"]),
            int(shape["ancestor_chain"][-1]["block_id"]),
        )
        for shape in target
    )
    total_vertices = sum(len(shape["vertices"]) for shape in target)
    total_triangles = sum(len(shape["triangles"]) for shape in target)

    state_keys = {
        json.dumps(
            {
                "texture_reference": shape["texture_reference"],
                "flags": shape["flags"],
                "alpha_test": shape["alpha_test"],
                "alpha_threshold": shape["alpha_threshold"],
                "depth_test": shape["depth_test"],
                "depth_write": shape["depth_write"],
                "depth_function": shape["depth_function"],
                "texture_apply_mode": shape["texture_apply_mode"],
                "material": shape["material"],
            },
            sort_keys=True,
        )
        for shape in target
    }
    per_vertex_arrays_complete = all(
        len(shape["vertices"])
        == len(shape["normals"])
        == len(shape["uvs"])
        == len(shape["colors"])
        for shape in target
    )

    composed_transforms: list[bool] = []
    for shape in target:
        composed = identity_transform()
        for ancestor in shape["ancestor_chain"]:
            composed = compose(composed, ancestor["transform_to_parent"])
        composed = compose(composed, shape["local_transform"])
        composed_transforms.append(transforms_close(composed, shape["global_transform"]))

    ancestor_chains = [shape["ancestor_chain"] for shape in target]
    nested_contract = (
        all(len(chain) == 2 for chain in ancestor_chains)
        and all(chain[0]["block_id"] == 0 for chain in ancestor_chains)
        and all(chain[0]["name"] == "Ex_DE_shipwreck" for chain in ancestor_chains)
        and all(is_identity(chain[0]["transform_to_parent"]) for chain in ancestor_chains)
        and all(not is_identity(chain[1]["transform_to_parent"]) for chain in ancestor_chains)
        and all(not is_identity(shape["local_transform"]) for shape in target)
        and all(not is_identity(shape["global_transform"]) for shape in target)
        and len({chain[1]["block_id"] for chain in ancestor_chains}) == len(target)
        and all(composed_transforms)
    )

    coordinates = [vertex for shape in target for vertex in shape["vertices"]]
    bounds = {
        "min": [min(float(vertex[axis]) for vertex in coordinates) for axis in range(3)],
        "max": [max(float(vertex[axis]) for vertex in coordinates) for axis in range(3)],
    }
    bounds_match = all(
        math.isclose(bounds[side][axis], EXPECTED_BOUNDS[side][axis], abs_tol=1e-4)
        for side in ("min", "max")
        for axis in range(3)
    )

    identity = [
        record
        for record in records(args.identity_trace, IDENTITY_PREFIX)
        if record.get("color") == "cyan"
    ]
    runtime_identity = (
        len(identity) == 1
        and identity[0].get("vertices") == str(TARGET_VERTICES)
        and identity[0].get("triangles") == str(TARGET_TRIANGLES)
        and identity[0].get("expected_occurrences") == "1"
    )

    variants: dict[str, dict[str, str]] = {}
    variants_pass = True
    for name, path, expected_suppressed, expected_submitted in (
        ("control", args.control_trace, "0", "1"),
        ("suppressed", args.suppressed_trace, "1", "0"),
    ):
        selected = records(path, TARGET_PREFIX)
        variants_pass = variants_pass and (
            len(selected) == 1
            and selected[0].get("vertices") == str(TARGET_VERTICES)
            and selected[0].get("triangles") == str(TARGET_TRIANGLES)
            and selected[0].get("suppressed") == expected_suppressed
            and selected[0].get("submitted") == expected_submitted
        )
        variants[name] = selected[0] if len(selected) == 1 else {}

    guard_paths = tuple(args.guard) if args.guard else DEFAULT_GUARDS
    guard_targets: list[dict[str, str]] = []
    for path in guard_paths:
        matches = [
            record
            for record in records(path, GUARD_PREFIX)
            if record.get("phase") == "post_door_exterior"
            and record.get("vertices") == str(TARGET_VERTICES)
            and record.get("count") == str(TARGET_INDICES)
        ]
        if len(matches) == 1:
            guard_targets.append(matches[0])
    runtime_matrix_contract = (
        len(guard_targets) == 3
        and {record.get("projection_hash") for record in guard_targets}
        == {"11a107ac15cb05cb"}
        and {record.get("matrix_hash") for record in guard_targets}
        == {"2b985e08d57da549"}
        and {record.get("referenced") for record in guard_targets}
        == {str(TARGET_INDICES)}
        and {record.get("positive_w") for record in guard_targets} == {"3984"}
        and {record.get("negative_w") for record in guard_targets} == {"3543"}
        and {record.get("near_zero_w") for record in guard_targets} == {"0"}
    )

    source_passed, source_details = source_contract()
    checks = {
        "owner_hashes_match": (
            sha256(args.bsa) == EXPECTED_BSA_SHA256
            and sha256(args.nif) == EXPECTED_NIF_SHA256
        ),
        "export_schema_and_source_match": (
            document.get("schema") == 2
            and document.get("source_name") == "ex_de_shipwreck.nif"
            and "Version 4.0.0.2" in document.get("nif_version", "")
        ),
        "exact_19_shape_merge_membership": (
            actual_shapes == EXPECTED_SHAPES
            and total_vertices == TARGET_VERTICES
            and total_triangles == TARGET_TRIANGLES
        ),
        "merge_state_and_arrays_are_compatible": (
            len(state_keys) == 1
            and target[0]["texture_reference"] == TARGET_TEXTURE_REFERENCE
            and per_vertex_arrays_complete
        ),
        "nested_transform_composition_is_complete": nested_contract,
        "transformed_owner_bounds_match": bounds_match,
        "openmw_and_ps3_source_contract_matches": source_passed,
        "wp986_runtime_identity_matches": runtime_identity,
        "wp987_control_and_suppression_identity_match": variants_pass,
        "three_run_matrix_and_clip_contract_matches": runtime_matrix_contract,
    }
    result = {
        "schema_version": 1,
        "work_package": "WP-988",
        "passed": all(checks.values()),
        "checks": checks,
        "owner": {
            "bsa_sha256": sha256(args.bsa),
            "nif_path": "meshes/x/ex_de_shipwreck.nif",
            "nif_sha256": sha256(args.nif),
            "owner_content_embedded": False,
        },
        "merge": {
            "texture": TARGET_TEXTURE,
            "shape_count": len(target),
            "vertices": total_vertices,
            "triangles": total_triangles,
            "indices": TARGET_INDICES,
            "members": [
                {
                    "block_id": block,
                    "traversal_ordinal": traversal,
                    "name": name,
                    "vertices": vertices,
                    "triangles": triangles,
                    "parent_block_id": parent,
                }
                for block, traversal, name, vertices, triangles, parent in actual_shapes
            ],
            "transformed_bounds": bounds,
        },
        "transform_audit": {
            "ancestor_chain_order": "root_to_parent_then_shape_local",
            "chain_depth_per_shape": 2,
            "nonidentity_shape_local_transforms": sum(
                not is_identity(shape["local_transform"]) for shape in target
            ),
            "nonidentity_parent_transforms": sum(
                not is_identity(chain[1]["transform_to_parent"])
                for chain in ancestor_chains
            ),
            "composed_global_transforms_matched": sum(composed_transforms),
            "source_contract": source_details,
            "nif_ancestor_transform_omission_supported": False,
            "extra_ps3_nif_transform_required": False,
            "extra_ps3_nif_transform_would_double_apply": True,
        },
        "runtime_cross_check": {
            "wp986_cyan_identity": {
                field: identity[0].get(field, "")
                for field in (
                    "vertices",
                    "triangles",
                    "expected_occurrences",
                    "visible_triangles",
                    "visible",
                )
            }
            if len(identity) == 1
            else {},
            "wp987_variants": {
                name: {
                    field: record.get(field, "")
                    for field in ("vertices", "triangles", "suppressed", "submitted")
                }
                for name, record in variants.items()
            },
            "guard_runs": len(guard_targets),
            "projection_hash": "11a107ac15cb05cb",
            "model_view_hash": "2b985e08d57da549",
            "positive_w_indices": 3984,
            "negative_w_indices": 3543,
            "near_zero_w_indices": 0,
        },
        "finding": {
            "semantic_asset_identity_proved": True,
            "semantic_identity": (
                "the 19-shape weathered-wood merge from meshes/x/"
                "ex_de_shipwreck.nif"
            ),
            "valid_owner_geometry": True,
            "permanent_suppression_rejected": True,
            "nested_nif_transform_defect_proved": False,
            "runtime_instance_or_camera_transform_correct_proved": False,
            "malformed_exterior_repaired": False,
            "production_behavior_changed": False,
        },
        "hardware_boundary": {
            "physical_ps3_evidence": False,
            "hardware_package_created": False,
            "hardware_test_requested": False,
        },
    }
    output = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
