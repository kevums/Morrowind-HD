#!/usr/bin/env python3
"""Verify and classify the WP992 owner-shipwreck collision-query trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


EXPECTED_EBOOT_SHA256 = (
    "61204d8bb945012ada71c2918807d915486ed73d63bcb1f0bfe934a499b0f6b4"
)
TRACE_NAME = "collision-query-trace.txt"
PREFIX = "OPENMW_PS3_WP992_COLLISION "
SHIPWRECK_ID = "ex_de_shipwreck"
RAY_MODES = {
    "global_world_short",
    "global_all_short",
    "direct_target_down",
    "direct_target_up",
    "global_world_full",
}
SWEEP_MODES = {"global_actor", "direct_target_actor"}
RUNTIME_AABB_MIN = (131614.612409, 36625.529450, -586.216263)
RUNTIME_AABB_MAX = (133167.640265, 39106.733120, 861.058518)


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
            raise ValueError(f"line {line_number} is not WP992 schema 1")
        records.append(record)
    return records


def as_float(record: dict[str, str], key: str) -> float:
    value = float(record[key])
    if not math.isfinite(value):
        raise ValueError(f"non-finite {key} at line {record['_line']}")
    return value


def as_int(record: dict[str, str], key: str) -> int:
    return int(record[key], 10)


def near(actual: float, expected: float, tolerance: float = 0.01) -> bool:
    return abs(actual - expected) <= tolerance


def hit(record: dict[str, str]) -> bool:
    return as_int(record, "hit") == 1


def global_shipwreck_hit(record: dict[str, str]) -> bool:
    return hit(record) and record.get("hit_id") == SHIPWRECK_ID


def classify(
    proxy: dict[str, str],
    rays: dict[str, dict[str, str]],
    sweeps: dict[str, dict[str, str]],
    result: dict[str, str],
) -> str:
    if as_int(proxy, "target") != 1 or as_int(proxy, "shape") != 1:
        return "shipwreck_target_or_shape_missing"
    if as_int(proxy, "proxy") != 1 or as_int(proxy, "world_index") < 0:
        return "shipwreck_proxy_or_world_membership_missing"

    direct_down = hit(rays["direct_target_down"])
    direct_up = hit(rays["direct_target_up"])
    global_world = global_shipwreck_hit(rays["global_world_short"])
    global_all = global_shipwreck_hit(rays["global_all_short"])
    direct_sweep = hit(sweeps["direct_target_actor"])
    global_sweep = global_shipwreck_hit(sweeps["global_actor"])
    resolved_below_support = as_float(result, "result_z") < 250.0

    if direct_down:
        if global_world:
            if resolved_below_support:
                return "global_shipwreck_ray_hits_but_movement_solver_resolves_below_shipwreck"
            return "global_shipwreck_ray_and_movement_solver_resolve_shipwreck"
        if global_all:
            return "world_filter_excludes_directly_hittable_shipwreck"
        return "broadphase_misses_directly_hittable_shipwreck"
    if direct_up:
        return "downward_ray_backface_or_winding_rejection"
    if direct_sweep:
        if global_sweep:
            if resolved_below_support:
                return "actor_sweep_hits_shipwreck_but_movement_solver_policy_resolves_below_shipwreck"
            return "actor_sweep_and_movement_solver_resolve_shipwreck"
        return "global_actor_sweep_misses_directly_hittable_shipwreck"
    if global_world or global_all or global_sweep:
        return "global_and_direct_narrowphase_disagree"
    return "direct_shipwreck_ray_and_actor_sweep_narrowphase_miss"


def query_summary(record: dict[str, str]) -> dict[str, object]:
    did_hit = hit(record)
    result: dict[str, object] = {
        "hit": did_hit,
        "hit_id": record.get("hit_id"),
        "hit_group": as_int(record, "hit_group"),
        "hit_mask": as_int(record, "hit_mask"),
        "fraction": as_float(record, "fraction"),
        "hit_position": (
            [as_float(record, f"hit_{axis}") for axis in "xyz"]
            if did_hit
            else None
        ),
        "hit_normal": (
            [as_float(record, f"normal_{axis}") for axis in "xyz"]
            if did_hit
            else None
        ),
    }
    if record["event"] == "ray":
        result["from"] = [as_float(record, f"from_{axis}") for axis in "xyz"]
        result["to"] = [as_float(record, f"to_{axis}") for axis in "xyz"]
    else:
        result["from_z"] = as_float(record, "from_z")
        result["to_z"] = as_float(record, "to_z")
    return result


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    trace_path = evidence_dir / TRACE_NAME
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    for path in (trace_path, result_path, tty_path):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    records = parse_trace(trace_path)
    by_event: dict[str, list[dict[str, str]]] = {}
    for record in records:
        by_event.setdefault(record["event"], []).append(record)

    proxies = by_event.get("proxy", [])
    results = by_event.get("result", [])
    ray_records = by_event.get("ray", [])
    sweep_records = by_event.get("sweep", [])
    ray_counts = {
        mode: sum(record.get("mode") == mode for record in ray_records)
        for mode in RAY_MODES
    }
    sweep_counts = {
        mode: sum(record.get("mode") == mode for record in sweep_records)
        for mode in SWEEP_MODES
    }
    rays = {
        mode: next(record for record in ray_records if record.get("mode") == mode)
        for mode, count in ray_counts.items()
        if count == 1
    }
    sweeps = {
        mode: next(record for record in sweep_records if record.get("mode") == mode)
        for mode, count in sweep_counts.items()
        if count == 1
    }

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-992"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("collision_query_target_cell") == [16, 4]
        and stage.get("collision_query_target_reference") == SHIPWRECK_ID
        and stage.get("collision_query_mutates_production_state") is False
        and stage.get("player_placement_behavior_changed") is False
        and stage.get("collision_behavior_changed") is False
        and stage.get("rendering_behavior_changed") is False
        and stage.get("physical_ps3_evidence") is False
        and "wp992-collision-query-trace.enabled"
        in stage.get("enabled_sentinels", [])
    )
    checks["ordinary_door_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_destination_grid_matched") is True
        and base.get("cell_enomem_lines") == 0
    )
    checks["single_probe_generation"] = (
        len(proxies) == 1
        and len(results) == 1
        and as_int(proxies[0], "generation") == 1
        and as_int(results[0], "generation") == 1
    )
    checks["complete_ray_mode_set"] = (
        set(ray_counts) == RAY_MODES
        and all(count == 1 for count in ray_counts.values())
        and len(ray_records) == len(RAY_MODES)
    )
    checks["complete_sweep_mode_set"] = (
        set(sweep_counts) == SWEEP_MODES
        and all(count == 1 for count in sweep_counts.values())
        and len(sweep_records) == len(SWEEP_MODES)
    )

    proxy = proxies[0] if len(proxies) == 1 else {}
    result = results[0] if len(results) == 1 else {}
    checks["proxy_observation_complete"] = bool(proxy) and all(
        key in proxy
        for key in (
            "target",
            "shape",
            "proxy",
            "world_index",
            "world_objects",
            "group",
            "mask",
            "shape_type",
            "compound",
            "children",
            "collision_flags",
            "activation",
            "object_x",
            "object_y",
            "object_z",
            "shape_min_x",
            "shape_min_y",
            "shape_min_z",
            "shape_max_x",
            "shape_max_y",
            "shape_max_z",
            "proxy_min_x",
            "proxy_min_y",
            "proxy_min_z",
            "proxy_max_x",
            "proxy_max_y",
            "proxy_max_z",
        )
    )
    checks["result_observation_complete"] = bool(result) and all(
        key in result
        for key in (
            "input_x",
            "input_y",
            "input_z",
            "result_x",
            "result_y",
            "result_z",
        )
    )
    checks["query_values_finite"] = (
        set(rays) == RAY_MODES
        and set(sweeps) == SWEEP_MODES
        and all(
            math.isfinite(as_float(record, key))
            for record in [*rays.values(), *sweeps.values()]
            for key in ("fraction",)
        )
        and all(
            math.isfinite(as_float(record, key))
            for record in [*rays.values(), *sweeps.values()]
            if hit(record)
            for key in ("hit_x", "hit_y", "hit_z", "normal_x", "normal_y", "normal_z")
        )
    )
    checks["target_input_matches_wp990"] = bool(result) and (
        near(as_float(result, "input_x"), 132578.84375)
        and near(as_float(result, "input_y"), 37549.3828125)
        and near(as_float(result, "input_z"), 423.3595275878906)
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

    complete = (
        bool(proxy)
        and bool(result)
        and set(rays) == RAY_MODES
        and set(sweeps) == SWEEP_MODES
    )
    classification = (
        classify(proxy, rays, sweeps, result) if complete else "incomplete_query_trace"
    )
    proxy_summary: dict[str, object] | None = None
    if proxy:
        proxy_summary = {
            "target": as_int(proxy, "target") == 1,
            "shape": as_int(proxy, "shape") == 1,
            "proxy": as_int(proxy, "proxy") == 1,
            "world_index": as_int(proxy, "world_index"),
            "world_objects": as_int(proxy, "world_objects"),
            "group": as_int(proxy, "group"),
            "mask": as_int(proxy, "mask"),
            "shape_type": as_int(proxy, "shape_type"),
            "compound": as_int(proxy, "compound") == 1,
            "children": as_int(proxy, "children"),
            "collision_flags": as_int(proxy, "collision_flags"),
            "activation": as_int(proxy, "activation"),
            "object_position": [as_float(proxy, f"object_{axis}") for axis in "xyz"],
            "shape_aabb_min": [as_float(proxy, f"shape_min_{axis}") for axis in "xyz"],
            "shape_aabb_max": [as_float(proxy, f"shape_max_{axis}") for axis in "xyz"],
            "proxy_aabb_min": [as_float(proxy, f"proxy_min_{axis}") for axis in "xyz"],
            "proxy_aabb_max": [as_float(proxy, f"proxy_max_{axis}") for axis in "xyz"],
            "wp990_aabb_max_absolute_error": max(
                abs(as_float(proxy, f"shape_min_{axis}") - RUNTIME_AABB_MIN[index])
                for index, axis in enumerate("xyz")
            )
            if proxy
            else None,
        }
        proxy_summary["wp990_aabb_max_absolute_error"] = max(
            proxy_summary["wp990_aabb_max_absolute_error"],
            max(
                abs(as_float(proxy, f"shape_max_{axis}") - RUNTIME_AABB_MAX[index])
                for index, axis in enumerate("xyz")
            ),
        )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-992",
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
        "proxy": proxy_summary,
        "rays": {
            mode: query_summary(record) for mode, record in sorted(rays.items())
        },
        "sweeps": {
            mode: query_summary(record) for mode, record in sorted(sweeps.items())
        },
        "movement_solver": {
            "input": [as_float(result, f"input_{axis}") for axis in "xyz"]
            if result
            else None,
            "result": [as_float(result, f"result_{axis}") for axis in "xyz"]
            if result
            else None,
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
