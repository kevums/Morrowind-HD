#!/usr/bin/env python3
"""Verify and classify the WP990 owner-shipwreck vertical-placement trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


EXPECTED_EBOOT_SHA256 = (
    "c9c898b370f301049662bda48f3d086480b228d8829ed066139dd79831e699bf"
)
TRACE_NAME = "vertical-placement-trace.txt"
PREFIX = "OPENMW_PS3_WP990_VERTICAL "
DOOR_DESTINATION = (132578.84375, 37549.3828125, 403.3595275878906)
DOOR_YAW = 5.9829888343811035
SHIPWRECK_POSITION = (132474.25, 37845.8203125, -8.01099967956543)
SHIPWRECK_ROTATION = (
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
            raise ValueError(f"line {line_number} is not WP990 schema 1")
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


def near_angle(actual: float, expected: float, tolerance: float = 0.00001) -> bool:
    return abs(math.remainder(actual - expected, 2.0 * math.pi)) <= tolerance


def xyz(record: dict[str, str], prefix: str) -> list[float]:
    return [as_float(record, f"{prefix}_{axis}") for axis in "xyz"]


def classify(adjust: dict[str, str], updates: list[dict[str, str]]) -> str:
    initial = as_float(adjust, "initial_z")
    adjusted = as_float(adjust, "final_z")
    update_z = [as_float(record, "ref_z") for record in updates]
    if abs(adjusted - initial) > 1.0:
        return "immediate_forced_adjust_position_change"
    if update_z and min(update_z) < adjusted - 1.0:
        return "post_adjust_downward_motion"
    if update_z and max(update_z) > adjusted + 1.0:
        return "post_adjust_upward_motion"
    return "vertically_stable_over_observed_window"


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

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-990"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("vertical_placement_target_cell") == [16, 4]
        and stage.get("vertical_placement_target_reference") == "ex_de_shipwreck"
        and stage.get("player_placement_behavior_changed") is False
        and stage.get("collision_behavior_changed") is False
        and stage.get("rendering_behavior_changed") is False
        and stage.get("physical_ps3_evidence") is False
        and "wp990-vertical-placement-trace.enabled"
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
    checks["trace_event_set"] = all(
        by_event.get(event)
        for event in ("adjust", "ray", "adjust_moved", "shipwreck_collision", "update")
    )

    target_adjustments = [
        record
        for record in by_event.get("adjust", [])
        if as_int(record, "cell_x") == 16
        and as_int(record, "cell_y") == 4
        and near(as_float(record, "initial_x"), DOOR_DESTINATION[0])
        and near(as_float(record, "initial_y"), DOOR_DESTINATION[1])
        and near(as_float(record, "initial_z"), DOOR_DESTINATION[2])
    ]
    checks["owner_door_destination_entered_adjust_position"] = (
        len(target_adjustments) >= 1
        and all(
            as_int(record, "force") == 1
            and near_angle(as_float(record, "initial_yaw"), DOOR_YAW)
            for record in target_adjustments
        )
    )
    adjust = target_adjustments[-1] if target_adjustments else {}
    generation = as_int(adjust, "generation") if adjust else -1
    rays = [
        record
        for record in by_event.get("ray", [])
        if as_int(record, "generation") == generation
    ]
    moved = [
        record
        for record in by_event.get("adjust_moved", [])
        if as_int(record, "generation") == generation
    ]
    updates = [
        record
        for record in by_event.get("update", [])
        if as_int(record, "generation") == generation
    ]
    updates.sort(key=lambda record: as_int(record, "update"))

    checks["forced_trace_contract"] = bool(adjust) and (
        as_int(adjust, "trace_required") == 1
        and near(as_float(adjust, "trace_height"), 8192.0, 0.01)
        and len(rays) >= 1
        and near(as_float(rays[-1], "from_z"), as_float(adjust, "raised_z"), 0.01)
        and near(
            as_float(rays[-1], "to_z"),
            as_float(adjust, "raised_z") - as_float(adjust, "trace_height"),
            0.01,
        )
    )
    checks["adjust_move_committed"] = bool(adjust) and len(moved) >= 1 and (
        near(as_float(moved[-1], "ref_x"), as_float(adjust, "initial_x"), 0.01)
        and near(as_float(moved[-1], "ref_y"), as_float(adjust, "initial_y"), 0.01)
        and near(as_float(moved[-1], "ref_z"), as_float(adjust, "final_z"), 0.01)
    )

    shipwrecks = by_event.get("shipwreck_collision", [])
    valid_shipwrecks = [
        record
        for record in shipwrecks
        if as_int(record, "object") == 1
        and as_int(record, "shape") == 1
        and all(
            near(as_float(record, f"ref_{axis}"), expected, 0.01)
            for axis, expected in zip("xyz", SHIPWRECK_POSITION, strict=True)
        )
        and all(
            near(as_float(record, f"rot_{axis}"), expected, 0.00001)
            for axis, expected in zip("xyz", SHIPWRECK_ROTATION, strict=True)
        )
        and all(
            as_float(record, f"aabb_min_{axis}")
            < as_float(record, f"aabb_max_{axis}")
            for axis in "xyz"
        )
    ]
    checks["owner_shipwreck_collision_inserted"] = len(valid_shipwrecks) >= 1
    checks["bounded_post_transition_samples"] = len(updates) >= 8 and all(
        as_int(record, "exterior") == 1
        and as_int(record, "cell_x") == 16
        and as_int(record, "cell_y") == 4
        and as_int(record, "actor") == 1
        for record in updates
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

    ray = rays[-1] if rays else {}
    shipwreck = valid_shipwrecks[-1] if valid_shipwrecks else {}
    update_z = [as_float(record, "ref_z") for record in updates]
    camera_z = [as_float(record, "camera_z") for record in updates]
    collision_z = [as_float(record, "collision_z") for record in updates]
    first_downward_update = None
    if adjust:
        adjusted_z = as_float(adjust, "final_z")
        first_downward_update = next(
            (
                as_int(record, "update")
                for record in updates
                if as_float(record, "ref_z") < adjusted_z - 1.0
            ),
            None,
        )

    destination_inside_shipwreck_xy = False
    destination_inside_shipwreck_z = False
    if shipwreck:
        destination_inside_shipwreck_xy = all(
            as_float(shipwreck, f"aabb_min_{axis}")
            <= DOOR_DESTINATION[index]
            <= as_float(shipwreck, f"aabb_max_{axis}")
            for index, axis in enumerate("xy")
        )
        destination_inside_shipwreck_z = (
            as_float(shipwreck, "aabb_min_z")
            <= DOOR_DESTINATION[2]
            <= as_float(shipwreck, "aabb_max_z")
        )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-990",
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
        "generation": generation,
        "classification": classify(adjust, updates) if adjust else "missing_adjust",
        "adjust": {
            "initial": xyz(adjust, "initial") if adjust else None,
            "terrain_z": as_float(adjust, "terrain_z") if adjust else None,
            "water_z": as_float(adjust, "water_z") if adjust else None,
            "raised_z": as_float(adjust, "raised_z") if adjust else None,
            "traced": xyz(adjust, "traced") if adjust else None,
            "final_z": as_float(adjust, "final_z") if adjust else None,
            "initial_to_final_z": (
                as_float(adjust, "final_z") - as_float(adjust, "initial_z")
                if adjust
                else None
            ),
        },
        "identifying_ray": {
            "hit": as_int(ray, "hit") == 1 if ray else None,
            "hit_id": ray.get("hit_id") if ray else None,
            "collision_group": as_int(ray, "collision_group") if ray else None,
            "hit_position": xyz(ray, "hit") if ray else None,
            "hit_normal": xyz(ray, "normal") if ray else None,
        },
        "shipwreck_collision": {
            "insertions": len(shipwrecks),
            "valid_owner_insertions": len(valid_shipwrecks),
            "aabb_min": xyz(shipwreck, "aabb_min") if shipwreck else None,
            "aabb_max": xyz(shipwreck, "aabb_max") if shipwreck else None,
            "destination_inside_aabb_xy": destination_inside_shipwreck_xy,
            "destination_inside_aabb_z": destination_inside_shipwreck_z,
        },
        "updates": {
            "records": len(updates),
            "first_update": as_int(updates[0], "update") if updates else None,
            "last_update": as_int(updates[-1], "update") if updates else None,
            "elapsed_seconds": as_float(updates[-1], "elapsed") if updates else None,
            "ref_z_first": update_z[0] if update_z else None,
            "ref_z_last": update_z[-1] if update_z else None,
            "ref_z_min": min(update_z) if update_z else None,
            "ref_z_max": max(update_z) if update_z else None,
            "collision_z_first": collision_z[0] if collision_z else None,
            "collision_z_last": collision_z[-1] if collision_z else None,
            "camera_z_first": camera_z[0] if camera_z else None,
            "camera_z_last": camera_z[-1] if camera_z else None,
            "camera_z_min": min(camera_z) if camera_z else None,
            "camera_z_max": max(camera_z) if camera_z else None,
            "on_ground_records": sum(as_int(record, "on_ground") for record in updates),
            "first_downward_update": first_downward_update,
        },
        "physical_ps3_evidence": False,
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
