#!/usr/bin/env python3
"""Verify WP989's owner shipwreck-instance and recovered-camera placement."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any, Iterator


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ESM = ROOT.parent / "Morrowind/Data Files/Morrowind.esm"
DEFAULT_TRACE = (
    ROOT
    / "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002/"
    "perspective-worldlit-census.txt"
)
DEFAULT_OUTPUT = (
    ROOT / "reports/content/wp989-shipwreck-placement-verification.json"
)
EXPECTED_ESM_SHA256 = (
    "5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647"
)
EXPECTED_TRACE_SHA256 = (
    "ce21b9978e974435eb92e6b8c2287fb9b778b38058cd9375bc0ebdbbcc4996e6"
)
SHIPWRECK_REFNUM = 225362
INTERIOR_DOOR_REFNUM = 318216
TARGET_VERTICES = 3004
TARGET_INDICES = 7527
TARGET_PROJECTION_HASH = "11a107ac15cb05cb"
TARGET_MODEL_VIEW_HASH = "2b985e08d57da549"
TARGET_OBJECT_BOUNDS = {
    "min": [-287.648682, -1022.66663, -237.36145],
    "max": [288.836761, 1067.69629, 536.781372],
}
TARGET_PREFIX = "OPENMW_PS3_WP981_PERSPECTIVE_WORLDLIT "


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def records(path: Path) -> Iterator[tuple[str, bytes]]:
    with path.open("rb") as source:
        while header := source.read(16):
            if len(header) != 16:
                raise ValueError("truncated ESM record header")
            name = header[:4].decode("ascii")
            size = struct.unpack_from("<I", header, 4)[0]
            payload = source.read(size)
            if len(payload) != size:
                raise ValueError(f"truncated ESM {name} record")
            yield name, payload


def subrecords(payload: bytes) -> Iterator[tuple[str, bytes]]:
    offset = 0
    while offset < len(payload):
        if offset + 8 > len(payload):
            raise ValueError("truncated ESM subrecord header")
        name = payload[offset : offset + 4].decode("ascii")
        size = struct.unpack_from("<I", payload, offset + 4)[0]
        offset += 8
        value = payload[offset : offset + size]
        if len(value) != size:
            raise ValueError(f"truncated ESM {name} subrecord")
        offset += size
        yield name, value


def text(value: bytes) -> str:
    return value.rstrip(b"\0").decode("cp1252")


def parse_owner_cells(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for record_name, payload in records(path):
        if record_name != "CELL":
            continue
        cell_name = ""
        cell_grid: list[int] | None = None
        current: dict[str, Any] | None = None
        references: list[dict[str, Any]] = []
        for name, value in subrecords(payload):
            if name == "FRMR":
                current = {"refnum": struct.unpack_from("<I", value)[0]}
                references.append(current)
            elif current is None:
                if name == "NAME":
                    cell_name = text(value)
                elif name == "DATA" and len(value) >= 12:
                    _, x, y = struct.unpack_from("<Iii", value)
                    cell_grid = [x, y]
            elif name == "NAME":
                current["id"] = text(value)
            elif name in {"DATA", "DODT"} and len(value) >= 24:
                position = list(struct.unpack_from("<6f", value))
                current["position" if name == "DATA" else "destination"] = position
            elif name == "DNAM":
                current["destination_cell"] = text(value)
            elif name == "XSCL" and len(value) >= 4:
                current["scale"] = struct.unpack_from("<f", value)[0]
        for reference in references:
            refnum = reference["refnum"]
            if refnum == SHIPWRECK_REFNUM:
                result["shipwreck"] = {
                    **reference,
                    "cell_name": cell_name,
                    "cell_grid": cell_grid,
                }
            elif refnum == INTERIOR_DOOR_REFNUM:
                result["interior_door"] = {
                    **reference,
                    "cell_name": cell_name,
                    "cell_grid": cell_grid,
                }
    if set(result) != {"shipwreck", "interior_door"}:
        raise ValueError("required owner shipwreck/door references were not found")
    return result


def parse_tokens(line: str, prefix: str) -> dict[str, str]:
    if not line.startswith(prefix):
        raise ValueError(f"record does not start with {prefix!r}")
    result: dict[str, str] = {}
    for token in line[len(prefix) :].split():
        key, separator, value = token.partition("=")
        if not separator or not key or not value or key in result:
            raise ValueError(f"malformed trace token {token!r}")
        result[key] = value
    return result


def float_words(value: str) -> list[float]:
    result: list[float] = []
    for word in value.split(","):
        bits = int(word, 16)
        result.append(struct.unpack(">f", struct.pack(">I", bits))[0])
    return result


def parse_target_trace(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if not line.startswith(TARGET_PREFIX):
            continue
        header = parse_tokens(line, TARGET_PREFIX)
        if (
            int(header.get("vertices", "0")) != TARGET_VERTICES
            or int(header.get("count", "0")) != TARGET_INDICES
        ):
            continue
        details: dict[str, list[float]] = {}
        for detail in lines[index + 1 : index + 25]:
            name, separator, value = detail.partition("=")
            if separator and name in {
                "object_min",
                "object_max",
                "projection_matrix",
                "model_view_matrix",
                "mvp_matrix",
            }:
                details[name] = float_words(value)
        if set(details) != {
            "object_min",
            "object_max",
            "projection_matrix",
            "model_view_matrix",
            "mvp_matrix",
        }:
            raise ValueError("target trace matrix/bounds details are incomplete")
        return {"header": header, **details}
    raise ValueError("target WP981 shipwreck packet was not found")


Matrix = list[list[float]]


def identity4() -> Matrix:
    return [[1.0 if row == column else 0.0 for column in range(4)] for row in range(4)]


def matmul(left: Matrix, right: Matrix) -> Matrix:
    return [
        [sum(left[row][inner] * right[inner][column] for inner in range(4)) for column in range(4)]
        for row in range(4)
    ]


def rotation_x(angle: float) -> Matrix:
    cosine, sine = math.cos(angle), math.sin(angle)
    result = identity4()
    result[1][1], result[1][2] = cosine, -sine
    result[2][1], result[2][2] = sine, cosine
    return result


def rotation_y(angle: float) -> Matrix:
    cosine, sine = math.cos(angle), math.sin(angle)
    result = identity4()
    result[0][0], result[0][2] = cosine, sine
    result[2][0], result[2][2] = -sine, cosine
    return result


def rotation_z(angle: float) -> Matrix:
    cosine, sine = math.cos(angle), math.sin(angle)
    result = identity4()
    result[0][0], result[0][1] = cosine, -sine
    result[1][0], result[1][1] = sine, cosine
    return result


def rigid_inverse(matrix: Matrix) -> Matrix:
    result = identity4()
    for row in range(3):
        for column in range(3):
            result[row][column] = matrix[column][row]
    translation = [matrix[row][3] for row in range(3)]
    for row in range(3):
        result[row][3] = -sum(result[row][column] * translation[column] for column in range(3))
    return result


def affine_inverse(matrix: Matrix) -> Matrix:
    a, b, c = matrix[0][:3]
    d, e, f = matrix[1][:3]
    g, h, i = matrix[2][:3]
    determinant = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    if abs(determinant) < 1e-12:
        raise ValueError("singular affine matrix")
    inverse_determinant = 1.0 / determinant
    inverse_rotation = [
        [(e * i - f * h) * inverse_determinant, (c * h - b * i) * inverse_determinant, (b * f - c * e) * inverse_determinant],
        [(f * g - d * i) * inverse_determinant, (a * i - c * g) * inverse_determinant, (c * d - a * f) * inverse_determinant],
        [(d * h - e * g) * inverse_determinant, (b * g - a * h) * inverse_determinant, (a * e - b * d) * inverse_determinant],
    ]
    result = identity4()
    for row in range(3):
        for column in range(3):
            result[row][column] = inverse_rotation[row][column]
    translation = [matrix[row][3] for row in range(3)]
    for row in range(3):
        result[row][3] = -sum(inverse_rotation[row][column] * translation[column] for column in range(3))
    return result


def matrix4(values: list[float]) -> Matrix:
    if len(values) != 16:
        raise ValueError("expected 16 matrix elements")
    return [values[row * 4 : row * 4 + 4] for row in range(4)]


def max_abs_difference(left: Matrix, right: Matrix) -> float:
    return max(
        abs(left[row][column] - right[row][column])
        for row in range(4)
        for column in range(4)
    )


def circular_degrees_difference(left: float, right: float) -> float:
    return abs((left - right + 180.0) % 360.0 - 180.0)


def close_vector(left: list[float], right: list[float], tolerance: float) -> bool:
    return len(left) == len(right) and all(
        abs(a - b) <= tolerance for a, b in zip(left, right)
    )


def source_contract() -> dict[str, bool]:
    scene = (ROOT / "upstream/openmw/apps/openmw/mwworld/scene.cpp").read_text(
        encoding="utf-8"
    )
    teleport = (
        ROOT / "upstream/openmw/apps/openmw/mwworld/actionteleport.cpp"
    ).read_text(encoding="utf-8")
    door = (ROOT / "upstream/openmw/apps/openmw/mwclass/door.cpp").read_text(
        encoding="utf-8"
    )
    world = (ROOT / "upstream/openmw/apps/openmw/mwworld/worldimp.cpp").read_text(
        encoding="utf-8"
    )
    paging = (
        ROOT / "upstream/openmw/apps/openmw/mwrender/objectpaging.cpp"
    ).read_text(encoding="utf-8")
    bridge = (
        ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
    ).read_text(encoding="utf-8")
    return {
        "door_uses_owner_destination": "ptr.getCellRef().getDoorDest()" in door
        and "changeToCell(mCellId, mPosition, true)" in teleport,
        "cell_change_moves_and_rotates_to_destination": "mWorld.moveObject(player, pos.asVec3())" in scene
        and "mWorld.rotateObject(player, pos.asRotationVec3())" in scene,
        "cell_change_forces_position_adjustment": "player.getClass().adjustPosition(player, true)" in scene,
        "position_adjustment_traces_down": "mPhysics->traceDown(ptr, pos, height)" in world,
        "paging_uses_owner_reference_transform": "ref.mPosition - worldCenter" in paging
        and "osg::Quat(ref.mRotation.z()" in paging,
        "bridge_transposes_renderleaf_model_view": "copyMatrix(*leaf._modelview, draw.modelView)" in bridge
        and "source(column, row)" in bridge,
    }


def verify(esm: Path, trace_path: Path) -> dict[str, Any]:
    esm_hash = sha256(esm)
    trace_hash = sha256(trace_path)
    owner = parse_owner_cells(esm)
    target = parse_target_trace(trace_path)
    header = target["header"]
    shipwreck = owner["shipwreck"]
    door = owner["interior_door"]
    ship_position = shipwreck["position"]
    destination = door["destination"]

    # ObjectPaging builds qz(-z) * qy(-y) * qx(-x) in OSG's row-vector
    # convention. The PS3 bridge transpose exposes the equivalent column-vector
    # object rotation as Rx(-x) * Ry(-y) * Rz(-z).
    object_to_world = matmul(
        matmul(rotation_x(-ship_position[3]), rotation_y(-ship_position[4])),
        rotation_z(-ship_position[5]),
    )
    for component in range(3):
        object_to_world[component][3] = ship_position[component]
    model_view = matrix4(target["model_view_matrix"])
    view = matmul(model_view, rigid_inverse(object_to_world))
    camera_to_world = affine_inverse(view)
    camera_position = [camera_to_world[row][3] for row in range(3)]
    delta = [camera_position[index] - destination[index] for index in range(3)]
    xy_distance = math.hypot(delta[0], delta[1])
    forward = [-view[2][component] for component in range(3)]
    recovered_yaw = math.degrees(math.atan2(-forward[0], forward[1])) % 360.0
    destination_yaw = (-math.degrees(destination[5])) % 360.0
    yaw_difference = circular_degrees_difference(recovered_yaw, destination_yaw)
    rotation = identity4()
    rotation_transpose = identity4()
    for row in range(3):
        for column in range(3):
            rotation[row][column] = view[row][column]
            rotation_transpose[row][column] = view[column][row]
    orthogonal = matmul(rotation, rotation_transpose)
    rigid_error = max_abs_difference(orthogonal, identity4())
    source = source_contract()

    expected_ship_position = [
        132474.25,
        37845.8203125,
        -8.01099967956543,
        0.19896753132343292,
        0.19896753132343292,
        2.883283853530884,
    ]
    expected_destination = [
        132578.84375,
        37549.3828125,
        403.3595275878906,
        0.0,
        0.0,
        5.9829888343811035,
    ]
    checks = {
        "owner_esm_hash_matches": esm_hash == EXPECTED_ESM_SHA256,
        "owner_reference_records_match": shipwreck["id"].lower() == "ex_de_shipwreck"
        and shipwreck["cell_grid"] == [16, 4]
        and door["id"].lower() == "in_de_ship_cabindoor"
        and door["cell_name"] == "Unknown Shipwreck, Cabin"
        and close_vector(ship_position, expected_ship_position, 1e-9)
        and close_vector(destination, expected_destination, 1e-9),
        "accepted_trace_hash_matches": trace_hash == EXPECTED_TRACE_SHA256,
        "target_packet_contract_matches": header["phase"] == "post_door_exterior"
        and int(header["vertices"]) == TARGET_VERTICES
        and int(header["count"]) == TARGET_INDICES
        and header["projection_hash"] == TARGET_PROJECTION_HASH
        and header["matrix_hash"] == TARGET_MODEL_VIEW_HASH
        and int(header["positive_w"]) == 3984
        and int(header["negative_w"]) == 3543
        and int(header["near_zero_w"]) == 0,
        "object_bounds_match_owner_nif": close_vector(
            target["object_min"], TARGET_OBJECT_BOUNDS["min"], 0.001
        )
        and close_vector(target["object_max"], TARGET_OBJECT_BOUNDS["max"], 0.001),
        "owner_instance_factor_yields_rigid_view": rigid_error < 1e-6,
        "recovered_camera_xy_matches_destination": xy_distance < 2.0,
        "recovered_camera_yaw_matches_destination": yaw_difference < 0.0001,
        "destination_z_not_retained_at_trace": delta[2] < -300.0,
        "openmw_source_contract_matches": all(source.values()),
    }
    return {
        "schema_version": 1,
        "work_package": "WP-989",
        "passed": all(checks.values()),
        "checks": checks,
        "owner": {
            "esm_path": "Morrowind.esm",
            "esm_bytes": esm.stat().st_size,
            "esm_sha256": esm_hash,
            "shipwreck": {
                "cell_grid": shipwreck["cell_grid"],
                "refnum": shipwreck["refnum"],
                "id": shipwreck["id"],
                "position_rotation_radians": ship_position,
            },
            "interior_door": {
                "cell": door["cell_name"],
                "refnum": door["refnum"],
                "id": door["id"],
                "destination_position_rotation_radians": destination,
            },
        },
        "runtime": {
            "evidence": "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002",
            "trace_sha256": trace_hash,
            "target": {
                "vertices": int(header["vertices"]),
                "triangles": int(header["count"]) // 3,
                "indices": int(header["count"]),
                "projection_hash": header["projection_hash"],
                "model_view_hash": header["matrix_hash"],
                "object_bounds": {
                    "min": target["object_min"],
                    "max": target["object_max"],
                },
                "model_view_matrix": target["model_view_matrix"],
                "positive_w_indices": int(header["positive_w"]),
                "negative_w_indices": int(header["negative_w"]),
                "near_zero_w_indices": int(header["near_zero_w"]),
            },
            "new_rpcs3_run_performed": False,
            "physical_ps3_evidence": False,
        },
        "factorization": {
            "bridge_column_object_rotation": "Rx(-x) * Ry(-y) * Rz(-z)",
            "view_matrix": [value for row in view for value in row],
            "rigid_identity_max_abs_error": rigid_error,
            "camera_position": camera_position,
            "door_destination_position": destination[:3],
            "camera_minus_destination": delta,
            "camera_xy_distance_from_destination": xy_distance,
            "recovered_camera_yaw_degrees": recovered_yaw,
            "door_destination_camera_yaw_degrees": destination_yaw,
            "yaw_difference_degrees": yaw_difference,
            "destination_z_retained_at_trace": False,
        },
        "source_contract": source,
        "finding": {
            "owner_exterior_instance_transform_supported": True,
            "simple_ps3_model_view_misinterpretation_supported": False,
            "door_destination_xy_and_yaw_reached": True,
            "door_destination_z_present_at_trace": False,
            "immediate_adjust_position_snap_vs_later_fall_distinguished": False,
            "production_fix_justified": False,
            "malformed_exterior_repaired": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--esm", type=Path, default=DEFAULT_ESM)
    parser.add_argument("--trace", type=Path, default=DEFAULT_TRACE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = verify(args.esm, args.trace)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
