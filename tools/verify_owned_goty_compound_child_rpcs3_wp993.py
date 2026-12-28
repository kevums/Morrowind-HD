#!/usr/bin/env python3
"""Verify and classify the WP993 loaded shipwreck compound-child trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import verify_owned_goty_shipwreck_collision_support_wp991 as wp991


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = (
    "839499be9c5814173b21d8686be4ed86a491a38843496ed7f87559cd95dca70c"
)
EXPECTED_EXPORT_SHA256 = (
    "41c83beab1ba9d5e925ca948f2faae8d73218f4abe242c08599a7b3e6428823a"
)
TRACE_NAME = "compound-child-trace.txt"
PREFIX = "OPENMW_PS3_WP993_COMPOUND "
EXPORT_PATH = ROOT / ".cache/wp988-nif-candidates/ex_de_shipwreck-schema2.json"
WP992_PATH = (
    ROOT
    / "reports/runtime/wp992-collision-query-rpcs3-0001/"
    "collision-query-verification.json"
)
EXPECTED_BLOCKS = [
    191, 193, 195, 197, 199, 201, 203, 205, 207, 209, 211,
    213, 215, 217, 219, 221, 223, 225, 227, 229, 231, 233,
]
EXPECTED_TRIANGLE_COUNTS = [
    20, 10, 40, 9, 12, 10, 20, 12, 83, 20, 28,
    10, 10, 10, 10, 12, 10, 42, 44, 22, 28, 68,
]
EXPECTED_SELECTED = {(211, 14), (211, 15), (233, 14), (233, 16), (233, 51)}
WP991_SHORT_RAY_CANDIDATES = {(211, 14), (233, 51)}
WP991_FULL_TRACE_CANDIDATE_BELOW_SHORT_END = (233, 16)
SHIPWRECK = (
    132474.25,
    37845.8203125,
    -8.01099967956543,
    0.19896753132343292,
    0.19896753132343292,
    2.883283853530884,
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_trace(path: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for line_number, raw in enumerate(
        path.read_text(encoding="utf-8", errors="strict").splitlines(), 1
    ):
        if not raw.startswith(PREFIX):
            continue
        record: dict[str, str] = {"_line": str(line_number)}
        for token in raw[len(PREFIX) :].split():
            if "=" not in token:
                raise ValueError(f"line {line_number} has a non-key token: {token}")
            key, value = token.split("=", 1)
            if key in record:
                raise ValueError(f"line {line_number} repeats key: {key}")
            record[key] = value
        if record.get("schema") != "1" or "event" not in record:
            raise ValueError(f"line {line_number} is not WP993 schema 1")
        records.append(record)
    return records


def as_int(record: dict[str, str], key: str) -> int:
    return int(record[key], 10)


def as_float(record: dict[str, str], key: str) -> float:
    value = float(record[key])
    if not math.isfinite(value):
        raise ValueError(f"non-finite {key} at line {record['_line']}")
    return value


def vector(record: dict[str, str], prefix: str) -> list[float]:
    return [as_float(record, f"{prefix}_{axis}") for axis in "xyz"]


def max_point_error(actual: list[list[float]], expected: list[list[float]]) -> float:
    return max(
        abs(actual[point][axis] - expected[point][axis])
        for point in range(3)
        for axis in range(3)
    )


def selected_static_comparison(
    triangles: list[dict[str, str]], exported: dict[str, object]
) -> dict[str, object]:
    shapes = {shape["block_id"]: shape for shape in exported["shapes"] if shape["collision"]}
    rotation = wp991.matmul(
        wp991.matmul(wp991.rotation_x(-SHIPWRECK[3]), wp991.rotation_y(-SHIPWRECK[4])),
        wp991.rotation_z(-SHIPWRECK[5]),
    )
    translation = list(SHIPWRECK[:3])
    rows: list[dict[str, object]] = []
    for record in triangles:
        block = as_int(record, "expected_block")
        triangle_ordinal = as_int(record, "triangle")
        shape = shapes[block]
        indices = shape["triangles"][triangle_ordinal]
        expected_root = [list(shape["vertices"][index]) for index in indices]
        expected_local = [
            wp991.inverse_nif_transform(point, shape["global_transform"])
            for point in expected_root
        ]
        expected_world = [
            wp991.add(wp991.matvec(rotation, point), translation)
            for point in expected_root
        ]
        actual_local = [vector(record, f"local_{index}") for index in range(3)]
        actual_world = [vector(record, f"world_{index}") for index in range(3)]
        rows.append(
            {
                "child": as_int(record, "child"),
                "block": block,
                "triangle": triangle_ordinal,
                "candidate": as_int(record, "candidate") == 1,
                "intersection_z": as_float(record, "intersection_z"),
                "local_max_absolute_error": max_point_error(actual_local, expected_local),
                "world_max_absolute_error": max_point_error(actual_world, expected_world),
                "actual_local": actual_local,
                "expected_local": expected_local,
                "actual_world": actual_world,
                "expected_world": expected_world,
                "normal": vector(record, "normal"),
            }
        )
    return {
        "triangles": rows,
        "local_max_absolute_error": max(
            (row["local_max_absolute_error"] for row in rows), default=None
        ),
        "world_max_absolute_error": max(
            (row["world_max_absolute_error"] for row in rows), default=None
        ),
    }


def classify(
    summary: dict[str, str],
    comparison: dict[str, object],
    candidate_keys: set[tuple[int, int]],
) -> str:
    if as_int(summary, "valid") != 1 or as_int(summary, "children") != 22:
        return "loaded_compound_contract_invalid"
    if as_int(summary, "triangles_full") != 530:
        return "loaded_triangle_count_differs_from_owner_export"
    world_error = comparison["world_max_absolute_error"]
    if world_error is None or world_error > 0.05:
        return "loaded_selected_triangle_vertices_differ_from_wp991_model"
    if candidate_keys != WP991_SHORT_RAY_CANDIDATES:
        return "loaded_manual_center_support_differs_from_wp991_model"
    if as_int(summary, "direct_down_hits") > 0:
        return "compound_dynamic_tree_misses_directly_hittable_children"
    if as_int(summary, "candidates_ray_aabb") == 0:
        return "child_bvh_aabb_query_culls_loaded_manual_support"
    return "child_optimized_raycast_misses_enumerated_loaded_support"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    trace_path = evidence_dir / TRACE_NAME
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    for path in (trace_path, result_path, tty_path, EXPORT_PATH, WP992_PATH):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    exported = json.loads(EXPORT_PATH.read_text(encoding="utf-8"))
    wp992_runtime = json.loads(WP992_PATH.read_text(encoding="utf-8"))
    records = parse_trace(trace_path)
    by_event: dict[str, list[dict[str, str]]] = {}
    for record in records:
        by_event.setdefault(record["event"], []).append(record)

    summaries = by_event.get("summary", [])
    results = by_event.get("result", [])
    children = by_event.get("child", [])
    triangles = [
        record for record in by_event.get("triangle", []) if record.get("phase") == "full"
    ]
    child_by_index = {as_int(record, "index"): record for record in children}
    selected_keys = {
        (as_int(record, "expected_block"), as_int(record, "triangle"))
        for record in triangles
        if (as_int(record, "expected_block"), as_int(record, "triangle"))
        in EXPECTED_SELECTED
    }
    candidate_keys = {
        (as_int(record, "expected_block"), as_int(record, "triangle"))
        for record in triangles
        if as_int(record, "candidate") == 1
    }
    comparison = selected_static_comparison(triangles, exported)

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-993"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("compound_child_target_cell") == [16, 4]
        and stage.get("compound_child_expected_children") == 22
        and stage.get("compound_child_expected_triangles") == 530
        and stage.get("compound_child_mutates_production_state") is False
        and stage.get("physical_ps3_evidence") is False
        and "wp993-compound-child-trace.enabled" in stage.get("enabled_sentinels", [])
        and "wp992-collision-query-trace.enabled" not in stage.get("enabled_sentinels", [])
    )
    checks["ordinary_door_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_destination_grid_matched") is True
        and base.get("cell_enomem_lines") == 0
    )
    checks["single_summary_and_result"] = (
        len(summaries) == 1
        and len(results) == 1
        and as_int(summaries[0], "generation") == 1
        and as_int(results[0], "generation") == 1
    )
    checks["complete_child_record_set"] = (
        len(children) == 22 and set(child_by_index) == set(range(22))
    )
    checks["child_owner_mapping_and_counts_recorded"] = all(
        as_int(child_by_index[index], "expected_block") == EXPECTED_BLOCKS[index]
        and as_int(child_by_index[index], "triangles_full")
        == EXPECTED_TRIANGLE_COUNTS[index]
        for index in range(22)
    ) if len(child_by_index) == 22 else False
    checks["selected_triangle_records_complete"] = selected_keys == EXPECTED_SELECTED
    summary = summaries[0] if len(summaries) == 1 else {}
    result = results[0] if len(results) == 1 else {}
    checks["summary_matches_child_records"] = bool(summary) and len(child_by_index) == 22 and (
        as_int(summary, "children") == 22
        and as_int(summary, "triangles_full")
        == sum(as_int(record, "triangles_full") for record in children)
        and as_int(summary, "candidates_full")
        == sum(as_int(record, "candidates_full") for record in children)
        and as_int(summary, "triangles_ray_aabb")
        == sum(as_int(record, "triangles_ray_aabb") for record in children)
        and as_int(summary, "candidates_ray_aabb")
        == sum(as_int(record, "candidates_ray_aabb") for record in children)
        and as_int(summary, "direct_down_hits")
        == sum(as_int(record, "down_hit") for record in children)
        and as_int(summary, "direct_up_hits")
        == sum(as_int(record, "up_hit") for record in children)
    )
    checks["static_inputs_are_accepted"] = (
        sha256_file(EXPORT_PATH) == EXPECTED_EXPORT_SHA256
        and exported.get("schema") == 2
        and len([shape for shape in exported["shapes"] if shape["collision"]]) == 22
        and wp992_runtime.get("passed") is True
        and wp992_runtime.get("classification")
        == "direct_shipwreck_ray_and_actor_sweep_narrowphase_miss"
    )
    checks["selected_static_comparison_completed"] = (
        len(comparison["triangles"]) >= len(EXPECTED_SELECTED)
        and comparison["local_max_absolute_error"] is not None
        and comparison["world_max_absolute_error"] is not None
    )
    checks["target_input_recorded"] = bool(result) and (
        abs(as_float(result, "input_x") - 132578.84375) <= 0.01
        and abs(as_float(result, "input_y") - 37549.3828125) <= 0.01
        and abs(as_float(result, "input_z") - 423.359528) <= 0.01
    )
    checks["trace_mirrored_to_tty"] = PREFIX in tty
    checks["no_fatal_or_allocation_failure"] = not any(
        marker.casefold() in tty.casefold()
        for marker in (
            "OPENMW_PS3_FATAL",
            "Segmentation fault",
            "Unhandled exception",
            "std::bad_alloc",
        )
    )

    complete = bool(summary) and bool(result) and len(child_by_index) == 22
    classification = (
        classify(summary, comparison, candidate_keys)
        if complete
        else "incomplete_compound_child_trace"
    )
    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-993",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "evidence": str(evidence_dir),
        "trace": str(trace_path),
        "trace_sha256": sha256_file(trace_path),
        "trace_records": len(records),
        "event_counts": {
            event: len(event_records)
            for event, event_records in sorted(by_event.items())
        },
        "classification": classification,
        "summary": {
            key: as_int(summary, key)
            for key in (
                "valid",
                "children",
                "dynamic_tree",
                "triangles_full",
                "candidates_full",
                "triangles_ray_aabb",
                "candidates_ray_aabb",
                "ray_aabb_children",
                "direct_down_hits",
                "direct_up_hits",
            )
        } if summary else None,
        "candidate_keys": [list(value) for value in sorted(candidate_keys)],
        "wp991_short_ray_candidate_keys": [
            list(value) for value in sorted(WP991_SHORT_RAY_CANDIDATES)
        ],
        "wp991_full_trace_candidate_below_short_end": {
            "key": list(WP991_FULL_TRACE_CANDIDATE_BELOW_SHORT_END),
            "intersection_z": -180.569147,
            "short_ray_end_z": 250.359528,
        },
        "selected_static_comparison": comparison,
        "children": [
            {
                "index": index,
                "expected_block": as_int(child_by_index[index], "expected_block"),
                "shape_type": as_int(child_by_index[index], "shape_type"),
                "concave": as_int(child_by_index[index], "concave") == 1,
                "ray_aabb": as_int(child_by_index[index], "ray_aabb") == 1,
                "triangles_full": as_int(child_by_index[index], "triangles_full"),
                "candidates_full": as_int(child_by_index[index], "candidates_full"),
                "triangles_ray_aabb": as_int(child_by_index[index], "triangles_ray_aabb"),
                "candidates_ray_aabb": as_int(child_by_index[index], "candidates_ray_aabb"),
                "down_hit": as_int(child_by_index[index], "down_hit") == 1,
                "down_fraction": as_float(child_by_index[index], "down_fraction"),
                "down_z": as_float(child_by_index[index], "down_z")
                if as_int(child_by_index[index], "down_hit") == 1 else None,
                "up_hit": as_int(child_by_index[index], "up_hit") == 1,
                "up_fraction": as_float(child_by_index[index], "up_fraction"),
                "up_z": as_float(child_by_index[index], "up_z")
                if as_int(child_by_index[index], "up_hit") == 1 else None,
                "scale": vector(child_by_index[index], "scale"),
                "origin": vector(child_by_index[index], "origin"),
                "world_aabb_min": vector(child_by_index[index], "world_min"),
                "world_aabb_max": vector(child_by_index[index], "world_max"),
            }
            for index in sorted(child_by_index)
        ],
        "movement_solver": {
            "input": vector(result, "input") if result else None,
            "result": vector(result, "result") if result else None,
        },
        "physical_ps3_evidence": False,
        "production_behavior_changed": False,
        "correct_exterior_rendering_claimed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--stage-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.evidence_dir, args.stage_result)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
