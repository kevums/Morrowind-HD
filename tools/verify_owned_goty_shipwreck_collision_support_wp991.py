#!/usr/bin/env python3
"""Verify owner shipwreck collision support at the ordinary door destination.

WP991 is a static companion to WP990.  It transforms the collision geometry
exported from the owner RootCollisionNode with OpenMW's exact physics-instance
rotation, proves that transform against WP990's runtime Bullet AABB, and then
intersects the destination ray and the player's conservative footprint.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / ".cache/wp988-nif-candidates/ex_de_shipwreck-schema2.json"
DEFAULT_NIF = ROOT / ".cache/wp988-owner-bsa/Morrowind/meshes/x/ex_de_shipwreck.nif"
DEFAULT_OWNER = ROOT / "reports/content/wp989-shipwreck-placement-verification.json"
DEFAULT_RUNTIME = (
    ROOT
    / "reports/runtime/wp990-vertical-placement-rpcs3-0001/vertical-placement-verification.json"
)
DEFAULT_OUTPUT = ROOT / "reports/content/wp991-shipwreck-collision-support-verification.json"

EXPECTED_EXPORT_SHA256 = "41c83beab1ba9d5e925ca948f2faae8d73218f4abe242c08599a7b3e6428823a"
EXPECTED_NIF_SHA256 = "6a513c6c14b3e6be472d52d1710edefee48edf891be999d75875a02cf06cd7bc"
EXPECTED_RUNTIME_SHA256 = "f71fe39d1941bc596fcdd3c615c05b93fd20b1fc353664ec632cb6f16f8f7b63"
EXPECTED_COLLISION_SHAPES = 22
EXPECTED_COLLISION_VERTICES = 672
EXPECTED_COLLISION_TRIANGLES = 530
ACTOR_HALF_EXTENTS = [29.279995, 28.479998, 66.5]
TRACE_HEIGHT = 8192.0
RAISE_HEIGHT = 20.0
MAX_WALKABLE_SLOPE_DEGREES = 46.0
AABB_TOLERANCE = 0.001
BULLET_CONCAVE_MARGIN = 0.0

Vector = list[float]
Matrix3 = list[list[float]]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rotation_x(angle: float) -> Matrix3:
    c, s = math.cos(angle), math.sin(angle)
    return [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]


def rotation_y(angle: float) -> Matrix3:
    c, s = math.cos(angle), math.sin(angle)
    return [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]


def rotation_z(angle: float) -> Matrix3:
    c, s = math.cos(angle), math.sin(angle)
    return [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]


def matmul(left: Matrix3, right: Matrix3) -> Matrix3:
    return [
        [sum(left[row][inner] * right[inner][column] for inner in range(3)) for column in range(3)]
        for row in range(3)
    ]


def matvec(matrix: Matrix3, vector: Vector) -> Vector:
    return [sum(matrix[row][column] * vector[column] for column in range(3)) for row in range(3)]


def transpose(matrix: Matrix3) -> Matrix3:
    return [[matrix[column][row] for column in range(3)] for row in range(3)]


def add(left: Vector, right: Vector) -> Vector:
    return [left[index] + right[index] for index in range(3)]


def subtract(left: Vector, right: Vector) -> Vector:
    return [left[index] - right[index] for index in range(3)]


def cross(left: Vector, right: Vector) -> Vector:
    return [
        left[1] * right[2] - left[2] * right[1],
        left[2] * right[0] - left[0] * right[2],
        left[0] * right[1] - left[1] * right[0],
    ]


def length(vector: Vector) -> float:
    return math.sqrt(sum(component * component for component in vector))


def normalized(vector: Vector) -> Vector:
    magnitude = length(vector)
    return [component / magnitude for component in vector] if magnitude else [0.0, 0.0, 0.0]


def close_vector(left: Vector, right: Vector, tolerance: float) -> bool:
    return len(left) == len(right) and all(abs(a - b) <= tolerance for a, b in zip(left, right))


def aabb(points: Iterable[Vector]) -> dict[str, Vector]:
    values = list(points)
    if not values:
        raise ValueError("cannot calculate an empty AABB")
    return {
        "min": [min(point[axis] for point in values) for axis in range(3)],
        "max": [max(point[axis] for point in values) for axis in range(3)],
    }


def aabb_error(calculated: dict[str, Vector], runtime: dict[str, Vector]) -> dict[str, Any]:
    minimum_delta = [calculated["min"][axis] - runtime["min"][axis] for axis in range(3)]
    maximum_delta = [calculated["max"][axis] - runtime["max"][axis] for axis in range(3)]
    return {
        "calculated_minus_runtime_min": minimum_delta,
        "calculated_minus_runtime_max": maximum_delta,
        "max_abs_component": max(abs(value) for value in minimum_delta + maximum_delta),
    }


def transform_aabb(
    bounds: dict[str, Vector], rotation: Matrix3, translation: Vector, scale: float = 1.0, margin: float = 0.0
) -> dict[str, Vector]:
    center = [(bounds["min"][axis] + bounds["max"][axis]) * 0.5 for axis in range(3)]
    half = [
        (bounds["max"][axis] - bounds["min"][axis]) * 0.5 * abs(scale) + margin
        for axis in range(3)
    ]
    world_center = add(matvec(rotation, [component * scale for component in center]), translation)
    world_half = [
        sum(abs(rotation[row][column]) * half[column] for column in range(3)) for row in range(3)
    ]
    return {
        "min": [world_center[axis] - world_half[axis] for axis in range(3)],
        "max": [world_center[axis] + world_half[axis] for axis in range(3)],
    }


def union_aabbs(bounds: Iterable[dict[str, Vector]]) -> dict[str, Vector]:
    values = list(bounds)
    if not values:
        raise ValueError("cannot union empty AABBs")
    return {
        "min": [min(value["min"][axis] for value in values) for axis in range(3)],
        "max": [max(value["max"][axis] for value in values) for axis in range(3)],
    }


def inverse_nif_transform(point: Vector, transform: dict[str, Any]) -> Vector:
    rotation = transform["rotation_rows"]
    scale = float(transform["scale"])
    if abs(scale) < 1e-12:
        raise ValueError("NIF shape has a singular global scale")
    local = matvec(transpose(rotation), subtract(point, transform["translation"]))
    return [component / scale for component in local]


def emulate_bullet_compound_aabb(
    shapes: list[dict[str, Any]], instance_rotation: Matrix3, instance_translation: Vector
) -> dict[str, Any]:
    child_bounds: list[dict[str, Vector]] = []
    for shape in shapes:
        transform = shape["global_transform"]
        raw_vertices = [inverse_nif_transform(list(vertex), transform) for vertex in shape["vertices"]]
        child_bounds.append(
            transform_aabb(
                aabb(raw_vertices),
                transform["rotation_rows"],
                transform["translation"],
                float(transform["scale"]),
                BULLET_CONCAVE_MARGIN,
            )
        )
    compound_local = union_aabbs(child_bounds)
    without_compound_margin = transform_aabb(compound_local, instance_rotation, instance_translation)
    with_compound_margin = transform_aabb(
        compound_local, instance_rotation, instance_translation, margin=BULLET_CONCAVE_MARGIN
    )
    return {
        "child_triangle_margin": BULLET_CONCAVE_MARGIN,
        "compound_local_aabb": compound_local,
        "world_without_compound_margin": without_compound_margin,
        "world_with_compound_margin": with_compound_margin,
    }


def barycentric_xy(point: Vector, triangle: list[Vector], epsilon: float = 1e-8) -> Vector | None:
    a, b, c = triangle
    denominator = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(denominator) <= epsilon:
        return None
    first = ((b[1] - c[1]) * (point[0] - c[0]) + (c[0] - b[0]) * (point[1] - c[1])) / denominator
    second = ((c[1] - a[1]) * (point[0] - c[0]) + (a[0] - c[0]) * (point[1] - c[1])) / denominator
    third = 1.0 - first - second
    if min(first, second, third) < -epsilon:
        return None
    return [first, second, third]


def triangle_z(point: Vector, triangle: list[Vector]) -> float | None:
    weights = barycentric_xy(point, triangle)
    if weights is None:
        return None
    return sum(weights[index] * triangle[index][2] for index in range(3))


def clip_polygon_axis(
    polygon: list[Vector], axis: int, boundary: float, keep_less: bool, epsilon: float = 1e-8
) -> list[Vector]:
    if not polygon:
        return []

    def inside(point: Vector) -> bool:
        return point[axis] <= boundary + epsilon if keep_less else point[axis] >= boundary - epsilon

    result: list[Vector] = []
    previous = polygon[-1]
    previous_inside = inside(previous)
    for current in polygon:
        current_inside = inside(current)
        if current_inside != previous_inside:
            denominator = current[axis] - previous[axis]
            if abs(denominator) > epsilon:
                factor = (boundary - previous[axis]) / denominator
                result.append(
                    [previous[index] + factor * (current[index] - previous[index]) for index in range(3)]
                )
        if current_inside:
            result.append(current)
        previous = current
        previous_inside = current_inside
    return result


def clip_to_actor_rectangle(triangle: list[Vector], destination: Vector, actor_world_yaw: float) -> list[Vector]:
    c, s = math.cos(actor_world_yaw), math.sin(actor_world_yaw)
    local: list[Vector] = []
    for point in triangle:
        dx, dy = point[0] - destination[0], point[1] - destination[1]
        local.append([c * dx + s * dy, -s * dx + c * dy, point[2]])
    polygon = local
    for axis, boundary, keep_less in (
        (0, ACTOR_HALF_EXTENTS[0], True),
        (0, -ACTOR_HALF_EXTENTS[0], False),
        (1, ACTOR_HALF_EXTENTS[1], True),
        (1, -ACTOR_HALF_EXTENTS[1], False),
    ):
        polygon = clip_polygon_axis(polygon, axis, boundary, keep_less)
    return polygon


def source_contract() -> dict[str, bool]:
    exporter = (ROOT / "tools/nif_content_exporter/main.cpp").read_text(encoding="utf-8")
    bullet_loader = (ROOT / "upstream/openmw/components/nifbullet/bulletnifloader.cpp").read_text(
        encoding="utf-8"
    )
    convert = (ROOT / "upstream/openmw/components/misc/convert.hpp").read_text(encoding="utf-8")
    scene = (ROOT / "upstream/openmw/apps/openmw/mwworld/scene.cpp").read_text(encoding="utf-8")
    physics_object = (ROOT / "upstream/openmw/apps/openmw/mwphysics/object.cpp").read_text(encoding="utf-8")
    physics_system = (ROOT / "upstream/openmw/apps/openmw/mwphysics/physicssystem.cpp").read_text(
        encoding="utf-8"
    )
    physics_scheduler = (ROOT / "upstream/openmw/apps/openmw/mwphysics/mtphysics.cpp").read_text(
        encoding="utf-8"
    )
    static_class = (ROOT / "upstream/openmw/apps/openmw/mwclass/static.cpp").read_text(encoding="utf-8")
    movement = (ROOT / "upstream/openmw/apps/openmw/mwphysics/movementsolver.cpp").read_text(
        encoding="utf-8"
    )
    trace = (ROOT / "upstream/openmw/apps/openmw/mwphysics/trace.cpp").read_text(encoding="utf-8")
    constants = (ROOT / "upstream/openmw/components/misc/constants.hpp").read_text(encoding="utf-8")
    return {
        "export_vertices_are_nif_root_transformed": "vertex = result.globalTransform.ApplyTransform(vertex)" in exporter,
        "pre_gamebryo_root_collision_node_is_selected": "child->mRecordType == Nif::RC_RootCollisionNode" in bullet_loader
        and "args.mIsCollisionNode = true" in bullet_loader,
        "bullet_loader_composes_geometry_parent_transforms": "transform *= parent->mNiNode.mTransform.toMatrix()" in bullet_loader
        and "mCompoundShape->addChildShape(trans, childShape.get())" in bullet_loader,
        "physics_rotation_is_qz_qy_qx_about_negative_axes": "btVector3(0, 0, -1), rotation[2]" in convert
        and "btVector3(0, -1, 0), rotation[1]" in convert
        and "btVector3(-1, 0, 0), rotation[0]" in convert,
        "scene_routes_nonactors_through_shared_rotation": "Misc::Convert::makeOsgQuat(pos)" in scene,
        "physics_object_uses_reference_position_rotation_and_scale": "makeCollisionObject(mShapeInstance->mCollisionShape.get()" in physics_object
        and "mShapeInstance->setLocalScaling(mScale)" in physics_object,
        "static_objects_request_world_collision_group": "MWPhysics::CollisionType_World" in static_class,
        "normal_root_collision_does_not_override_world_group": "case Resource::VisualCollisionType::None:" in physics_system
        and "collisionType = CollisionType_VisualOnly" in physics_system,
        "collision_object_registration_is_synchronous": "mCollisionWorld->addCollisionObject(collisionObject, collisionFilterGroup, collisionFilterMask)" in physics_scheduler,
        "trace_down_uses_actor_convex_sweep_then_world_heightmap_ray": "tracer.findGround(actor" in movement
        and "CollisionType_World | CollisionType_HeightMap" in movement
        and "world->convexSweepTest" in trace,
        "walkable_slope_is_46_degrees": "sMaxSlope = 46.0f" in constants,
    }


def transform_vertices(
    shapes: list[dict[str, Any]], rotation: Matrix3, translation: Vector
) -> tuple[list[Vector], list[dict[str, Any]]]:
    all_vertices: list[Vector] = []
    triangles: list[dict[str, Any]] = []
    for shape in shapes:
        world_vertices = [add(matvec(rotation, list(vertex)), translation) for vertex in shape["vertices"]]
        all_vertices.extend(world_vertices)
        for triangle_ordinal, indices in enumerate(shape["triangles"]):
            points = [world_vertices[index] for index in indices]
            normal = normalized(cross(subtract(points[1], points[0]), subtract(points[2], points[0])))
            triangles.append(
                {
                    "shape_block_id": shape["block_id"],
                    "shape_traversal_ordinal": shape["traversal_ordinal"],
                    "triangle_ordinal": triangle_ordinal,
                    "indices": indices,
                    "points": points,
                    "normal": normal,
                    "abs_normal_z": abs(normal[2]),
                }
            )
    return all_vertices, triangles


def summarize_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "shape_block_id": candidate["shape_block_id"],
        "shape_traversal_ordinal": candidate["shape_traversal_ordinal"],
        "triangle_ordinal": candidate["triangle_ordinal"],
        "normal": candidate["normal"],
        "abs_normal_z": candidate["abs_normal_z"],
        **({"intersection_z": candidate["intersection_z"]} if "intersection_z" in candidate else {}),
        **({"footprint_z_min": candidate["footprint_z_min"]} if "footprint_z_min" in candidate else {}),
        **({"footprint_z_max": candidate["footprint_z_max"]} if "footprint_z_max" in candidate else {}),
    }


def verify(export_path: Path, nif_path: Path, owner_path: Path, runtime_path: Path) -> dict[str, Any]:
    export_hash = sha256(export_path)
    nif_hash = sha256(nif_path)
    runtime_hash = sha256(runtime_path)
    nif_bytes = nif_path.read_bytes()
    exported = json.loads(export_path.read_text(encoding="utf-8"))
    owner = json.loads(owner_path.read_text(encoding="utf-8"))
    runtime = json.loads(runtime_path.read_text(encoding="utf-8"))

    ship = owner["owner"]["shipwreck"]["position_rotation_radians"]
    destination_record = owner["owner"]["interior_door"]["destination_position_rotation_radians"]
    destination = destination_record[:3]
    translation = ship[:3]
    # Misc::Convert builds qz(-z) * qy(-y) * qx(-x) in OSG's composition
    # convention.  The equivalent Bullet column-vector instance factor is
    # Rx(-x) * Ry(-y) * Rz(-z), independently proved here by the runtime AABB.
    physics_rotation = matmul(matmul(rotation_x(-ship[3]), rotation_y(-ship[4])), rotation_z(-ship[5]))
    alternate_rotation = matmul(matmul(rotation_z(-ship[5]), rotation_y(-ship[4])), rotation_x(-ship[3]))

    collision_shapes = [shape for shape in exported["shapes"] if shape["collision"]]
    vertices, triangles = transform_vertices(collision_shapes, physics_rotation, translation)
    alternate_vertices, _ = transform_vertices(collision_shapes, alternate_rotation, translation)
    calculated_aabb = aabb(vertices)
    alternate_aabb = aabb(alternate_vertices)
    runtime_aabb = {
        "min": runtime["shipwreck_collision"]["aabb_min"],
        "max": runtime["shipwreck_collision"]["aabb_max"],
    }
    physics_vertex_error = aabb_error(calculated_aabb, runtime_aabb)
    alternate_vertex_error = aabb_error(alternate_aabb, runtime_aabb)
    bullet_aabb = emulate_bullet_compound_aabb(collision_shapes, physics_rotation, translation)
    alternate_bullet_aabb = emulate_bullet_compound_aabb(collision_shapes, alternate_rotation, translation)
    bullet_without_margin_error = aabb_error(bullet_aabb["world_without_compound_margin"], runtime_aabb)
    bullet_with_margin_error = aabb_error(bullet_aabb["world_with_compound_margin"], runtime_aabb)
    alternate_bullet_error = aabb_error(
        alternate_bullet_aabb["world_with_compound_margin"], runtime_aabb
    )

    raised_z = runtime["adjust"]["raised_z"]
    lower_z = raised_z - TRACE_HEIGHT
    walkable_cosine = math.cos(math.radians(MAX_WALKABLE_SLOPE_DEGREES))
    center_candidates: list[dict[str, Any]] = []
    footprint_candidates: list[dict[str, Any]] = []
    actor_world_yaw = -destination_record[5]
    for triangle in triangles:
        intersection_z = triangle_z(destination, triangle["points"])
        if intersection_z is not None and lower_z <= intersection_z <= raised_z:
            center_candidates.append({**triangle, "intersection_z": intersection_z})
        clipped = clip_to_actor_rectangle(triangle["points"], destination, actor_world_yaw)
        if clipped:
            z_values = [point[2] for point in clipped]
            if max(z_values) >= lower_z and min(z_values) <= raised_z:
                footprint_candidates.append(
                    {
                        **triangle,
                        "footprint_z_min": max(min(z_values), lower_z),
                        "footprint_z_max": min(max(z_values), raised_z),
                    }
                )

    center_candidates.sort(key=lambda value: value["intersection_z"], reverse=True)
    footprint_candidates.sort(key=lambda value: value["footprint_z_max"], reverse=True)
    center_walkable = [value for value in center_candidates if value["abs_normal_z"] > walkable_cosine]
    footprint_walkable = [value for value in footprint_candidates if value["abs_normal_z"] > walkable_cosine]

    destination_local = matvec(transpose(physics_rotation), subtract(destination, translation))
    destination_roundtrip = add(matvec(physics_rotation, destination_local), translation)
    source = source_contract()
    summary = exported["summary"]
    collision_vertices = sum(len(shape["vertices"]) for shape in collision_shapes)
    collision_triangles = sum(len(shape["triangles"]) for shape in collision_shapes)
    selected_bullet_aabb = (
        bullet_aabb["world_with_compound_margin"]
        if bullet_with_margin_error["max_abs_component"] <= bullet_without_margin_error["max_abs_component"]
        else bullet_aabb["world_without_compound_margin"]
    )
    selected_bullet_error = (
        bullet_with_margin_error
        if bullet_with_margin_error["max_abs_component"] <= bullet_without_margin_error["max_abs_component"]
        else bullet_without_margin_error
    )
    transform_matches = selected_bullet_error["max_abs_component"] <= AABB_TOLERANCE
    alternate_rejected = selected_bullet_error["max_abs_component"] * 10 < alternate_bullet_error["max_abs_component"]

    if not transform_matches:
        classification = "instance_transform_not_reproduced"
        leading_cause = "static transform/export mismatch"
        production_fix_justified = False
    elif center_walkable:
        classification = "walkable_center_support_exists_but_runtime_ray_missed_world_collision"
        leading_cause = "runtime collision filter, mesh construction, or ray policy mismatch"
        production_fix_justified = False
    elif footprint_walkable:
        classification = "walkable_footprint_support_exists_but_runtime_convex_sweep_missed_it"
        leading_cause = "runtime collision mesh, convex sweep, filter, or actor-footprint mismatch"
        production_fix_justified = False
    else:
        classification = "owner_collision_topology_has_no_walkable_support_under_destination_footprint"
        leading_cause = "owner door destination and RootCollisionNode topology are incompatible with forced traceDown"
        production_fix_justified = False

    checks = {
        "owner_export_hash_matches": export_hash == EXPECTED_EXPORT_SHA256,
        "owner_nif_hash_matches": nif_hash == EXPECTED_NIF_SHA256,
        "owner_nif_has_root_collision_without_nc_marker": b"RootCollisionNode" in nif_bytes
        and b"NC" not in nif_bytes,
        "accepted_wp990_verification_hash_matches": runtime_hash == EXPECTED_RUNTIME_SHA256,
        "accepted_wp990_verification_passed": runtime["passed"] is True and runtime["work_package"] == "WP-990",
        "owner_reference_contract_matches": owner["passed"] is True
        and owner["owner"]["shipwreck"]["id"] == "ex_de_shipwreck"
        and owner["owner"]["shipwreck"]["cell_grid"] == [16, 4]
        and owner["owner"]["interior_door"]["cell"] == "Unknown Shipwreck, Cabin",
        "export_collision_contract_matches": exported["schema"] == 2
        and summary["source_shapes"] == 72
        and summary["excluded_shapes"] == EXPECTED_COLLISION_SHAPES
        and len(collision_shapes) == EXPECTED_COLLISION_SHAPES
        and collision_vertices == EXPECTED_COLLISION_VERTICES
        and collision_triangles == EXPECTED_COLLISION_TRIANGLES
        and all(not shape["renderable"] and shape["exclusion_reason"] == "collision_ancestor" for shape in collision_shapes)
        and all(shape["collision"] for shape in exported["shapes"] if not shape["renderable"]),
        "openmw_source_contract_matches": all(source.values()),
        "physics_transform_reproduces_runtime_aabb": transform_matches,
        "alternate_rz_ry_rx_factor_is_rejected_by_runtime_aabb": alternate_rejected,
        "destination_local_roundtrip_matches": close_vector(destination_roundtrip, destination, 1e-6),
        "static_support_classification_established": classification != "instance_transform_not_reproduced",
    }

    terrain_z = runtime["adjust"]["terrain_z"]
    return {
        "schema_version": 1,
        "work_package": "WP-991",
        "passed": all(checks.values()),
        "checks": checks,
        "inputs": {
            "owner_export": str(export_path.relative_to(ROOT)).replace("\\", "/"),
            "owner_export_sha256": export_hash,
            "owner_nif": str(nif_path.relative_to(ROOT)).replace("\\", "/"),
            "owner_nif_sha256": nif_hash,
            "owner_placement_verification": str(owner_path.relative_to(ROOT)).replace("\\", "/"),
            "accepted_wp990_verification": str(runtime_path.relative_to(ROOT)).replace("\\", "/"),
            "accepted_wp990_verification_sha256": runtime_hash,
            "new_rpcs3_run_performed": False,
            "physical_ps3_evidence": False,
        },
        "owner_collision": {
            "shapes": len(collision_shapes),
            "vertices": collision_vertices,
            "triangles": collision_triangles,
            "all_excluded_export_shapes_are_collision": all(
                shape["collision"] for shape in exported["shapes"] if not shape["renderable"]
            ),
        },
        "instance": {
            "position": translation,
            "rotation_radians": ship[3:6],
            "scale": 1.0,
            "physics_column_rotation": physics_rotation,
            "physics_order": "Rx(-x) * Ry(-y) * Rz(-z)",
            "destination_world": destination,
            "destination_shipwreck_local": destination_local,
            "destination_roundtrip_world": destination_roundtrip,
        },
        "runtime_aabb_proof": {
            "runtime_bullet_aabb": runtime_aabb,
            "exact_transformed_triangle_vertex_aabb": calculated_aabb,
            "exact_vertex_aabb_error": physics_vertex_error,
            "bullet_hierarchical_aabb": bullet_aabb,
            "selected_emulated_world_aabb": selected_bullet_aabb,
            "selected_emulated_error": selected_bullet_error,
            "world_without_compound_margin_error": bullet_without_margin_error,
            "world_with_compound_margin_error": bullet_with_margin_error,
            "accepted_tolerance": AABB_TOLERANCE,
            "alternate_rz_ry_rx_exact_vertex_aabb": alternate_aabb,
            "alternate_exact_vertex_error": alternate_vertex_error,
            "alternate_bullet_hierarchical_aabb": alternate_bullet_aabb,
            "alternate_bullet_error": alternate_bullet_error,
            "bullet_aabb_interpretation": "Bullet first encloses each rotated child triangle mesh, unions those child AABBs into a compound-local AABB, and encloses that cached AABB again under the instance rotation; zero concave/compound margin reproduces WP990 within float-rounding tolerance and the hierarchy is intentionally larger than the exact transformed triangle-vertex AABB",
        },
        "support_probe": {
            "raised_trace_start_z": raised_z,
            "trace_end_z": lower_z,
            "terrain_z": terrain_z,
            "max_walkable_slope_degrees": MAX_WALKABLE_SLOPE_DEGREES,
            "walkable_normal_z_threshold": walkable_cosine,
            "actor_half_extents": ACTOR_HALF_EXTENTS,
            "actor_world_yaw_radians": actor_world_yaw,
            "footprint_model": "conservative oriented rectangle around the traced actor collision shape",
            "center_ray": {
                "candidate_triangles": len(center_candidates),
                "walkable_triangles": len(center_walkable),
                "highest_candidate_z": center_candidates[0]["intersection_z"] if center_candidates else None,
                "highest_walkable_z": center_walkable[0]["intersection_z"] if center_walkable else None,
                "highest_candidates": [summarize_candidate(value) for value in center_candidates[:12]],
            },
            "actor_footprint": {
                "candidate_triangles": len(footprint_candidates),
                "walkable_triangles": len(footprint_walkable),
                "highest_candidate_z": footprint_candidates[0]["footprint_z_max"] if footprint_candidates else None,
                "highest_walkable_z": footprint_walkable[0]["footprint_z_max"] if footprint_walkable else None,
                "highest_candidates": [summarize_candidate(value) for value in footprint_candidates[:20]],
            },
            "runtime_identifying_ray_hit": runtime["identifying_ray"],
            "runtime_adjust_result_z": runtime["adjust"]["final_z"],
        },
        "source_contract": source,
        "expected_runtime_collision_contract": {
            "owner_static_requested_group": "CollisionType_World",
            "root_collision_visual_override": "None",
            "registration": "synchronous addCollisionObject",
            "ray_filter_mask": "CollisionType_World | CollisionType_HeightMap",
            "runtime_group_membership_still_requires_direct_observation": True,
        },
        "finding": {
            "classification": classification,
            "leading_cause": leading_cause,
            "physics_instance_transform_proven": transform_matches,
            "center_collision_triangle_below_destination": bool(center_candidates),
            "walkable_center_support_below_destination": bool(center_walkable),
            "collision_triangle_under_conservative_actor_footprint": bool(footprint_candidates),
            "walkable_support_under_conservative_actor_footprint": bool(footprint_walkable),
            "runtime_shipwreck_miss_explained": transform_matches and not center_walkable and not footprint_walkable,
            "production_fix_justified": production_fix_justified,
            "behavior_changed": False,
            "hardware_test_required": False,
        },
        "evidence_boundary": {
            "rpcs3_is_physical_ps3_evidence": False,
            "single_player_physical_start_to_visible_world": "pending_wp955_v1.84",
            "tes3mp_physical_start_to_visible_world": "open_not_tested",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, default=DEFAULT_EXPORT)
    parser.add_argument("--nif", type=Path, default=DEFAULT_NIF)
    parser.add_argument("--owner", type=Path, default=DEFAULT_OWNER)
    parser.add_argument("--runtime", type=Path, default=DEFAULT_RUNTIME)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    result = verify(arguments.export, arguments.nif, arguments.owner, arguments.runtime)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        "OPENMW_PS3_WP991_COLLISION_SUPPORT "
        f"passed={int(result['passed'])} "
        f"classification={result['finding']['classification']} "
        f"aabb_error={result['runtime_aabb_proof']['selected_emulated_error']['max_abs_component']:.9f} "
        f"center_walkable={result['support_probe']['center_ray']['walkable_triangles']} "
        f"footprint_walkable={result['support_probe']['actor_footprint']['walkable_triangles']}"
    )
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
