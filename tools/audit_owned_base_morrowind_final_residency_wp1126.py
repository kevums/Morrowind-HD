#!/usr/bin/env python3
"""Reconcile WP1125 runtime residency events with owned near Morrowind references."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

try:
    from inspect_esm3_exterior_refs import inspect_exterior
except ModuleNotFoundError:
    from tools.inspect_esm3_exterior_refs import inspect_exterior


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
DEFAULT_TTY = (
    ROOT
    / "reports/runtime/wp1125-base-morrowind-near-mixed-detail-priority-v1-rpcs3-0002/TTY.log"
)
DEFAULT_ESM = WORKSPACE / "Morrowind/Data Files/Morrowind.esm"
EVENT = re.compile(
    r"^(?:"
    r"OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ "
    r"id=(?P<initial_id>.*?) actor=(?P<initial_actor>[01])|"
    r"OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 "
    r"event=(?P<event>activate|retire) id=(?P<event_id>.*?) distance="
    r"|OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1 "
    r"retired=(?P<suspension_retired>[0-9]+)"
    r")",
    re.MULTILINE,
)
READY = re.compile(
    r"^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY schema=1 marker_written=1 "
    r"x=(?P<x>-?[0-9]+\.[0-9]+) y=(?P<y>-?[0-9]+\.[0-9]+) "
    r"z=(?P<z>-?[0-9]+\.[0-9]+) yaw=(?P<yaw>-?[0-9]+\.[0-9]+) ",
    re.MULTILINE,
)
RESIDENCY_UPDATE = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .* "
    r"residents=(?P<residents>[0-9]+) dormant=(?P<dormant>[0-9]+) "
    r"memory_blocked=(?P<memory_blocked>[01]) "
    r"before_activation_available=(?P<before_available>[0-9]+) .* "
    r"after_available=(?P<after_available>[0-9]+) ",
    re.MULTILINE,
)
INSTANCE_EVENT = re.compile(
    r"^(?:"
    r"OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1 slot=[0-9]+ "
    r"id=(?P<initial_id>.*?) actor=[01] collision_skeleton=[01] within_radius=[01] "
    r"x=(?P<initial_x>-?[0-9.]+) y=(?P<initial_y>-?[0-9.]+) .*|"
    r"OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 "
    r"event=(?P<event>activate|retire) id=(?P<event_id>.*?) "
    r"distance=(?P<distance>[0-9.]+) player_x=(?P<player_x>-?[0-9.]+) "
    r"player_y=(?P<player_y>-?[0-9.]+).*|"
    r"OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1 "
    r"retired=(?P<suspension_retired>[0-9]+).*"
    r")$",
    re.MULTILINE,
)


def normalize_id(value: str) -> str:
    return " ".join(value.strip().lower().split())


def angle_delta(left: float, right: float) -> float:
    return (left - right + math.pi) % (2.0 * math.pi) - math.pi


def visible_scenery(reference: dict[str, object]) -> bool:
    record_type = str(reference.get("record_type", ""))
    value = str(reference.get("id", ""))
    lowered = value.lower()
    if record_type == "DOOR":
        return lowered != "prisonmarker"
    if record_type != "STAT":
        return False
    return (
        (lowered.startswith("ex_") and not lowered.startswith("ex_nord_rock_"))
        or lowered.startswith("terrain_rock_")
        or lowered.startswith("flora_bc_tree_")
        or lowered.startswith("ex_nord_rock_")
        or lowered.startswith("flora_bc_fern_")
        or lowered.startswith("flora_bc_grass_")
        or lowered.startswith("flora_bc_knee_")
    )


COLLISION_SKELETON_IDS = {
    normalize_id(value)
    for value in (
        "CharGen_ship_trapdoor",
        "CharGenCollision - extra",
        "chargen boat",
        "chargen_plank",
        "ex_de_docks_center",
        "ex_de_docks_end",
    )
}
TRANSITION_IDS = {normalize_id("chargen customs door")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tty", type=Path, default=DEFAULT_TTY)
    parser.add_argument("--esm", type=Path, default=DEFAULT_ESM)
    parser.add_argument("--radius", type=float, default=2048.0)
    parser.add_argument("--work-package", default="WP-1126")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_path = args.tty.resolve(strict=True)
    esm_path = args.esm.resolve(strict=True)
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    ready = list(READY.finditer(tty))
    if len(ready) != 1:
        raise SystemExit(f"expected one final-camera marker, found {len(ready)}")
    ready_match = ready[0]
    camera_x = float(ready_match.group("x"))
    camera_y = float(ready_match.group("y"))
    camera_z = float(ready_match.group("z"))
    camera_yaw = float(ready_match.group("yaw"))
    capture_events = tty[: ready_match.start()]

    residents: Counter[str] = Counter()
    display_ids: dict[str, str] = {}
    event_counts: Counter[str] = Counter()
    underflows: Counter[str] = Counter()
    actor_ids: set[str] = set()
    suspension_retirement_mismatches = 0
    for match in EVENT.finditer(capture_events):
        suspension_retired = match.group("suspension_retired")
        if suspension_retired is not None:
            removable = [
                key
                for key, count in residents.items()
                if count > 0
                and key not in actor_ids
                and key not in COLLISION_SKELETON_IDS
                and key not in TRANSITION_IDS
            ]
            reconstructed_retired = sum(residents[key] for key in removable)
            for key in removable:
                residents[key] = 0
            event_counts["suspension_retire"] += reconstructed_retired
            if reconstructed_retired != int(suspension_retired):
                suspension_retirement_mismatches += 1
            continue
        initial_id = match.group("initial_id")
        event = match.group("event")
        value = initial_id if initial_id is not None else match.group("event_id")
        key = normalize_id(value)
        display_ids.setdefault(key, value.strip())
        if initial_id is not None:
            residents[key] += 1
            event_counts["initial"] += 1
            if match.group("initial_actor") == "1":
                actor_ids.add(key)
        elif event == "activate":
            residents[key] += 1
            event_counts["activate"] += 1
        else:
            event_counts["retire"] += 1
            if residents[key] <= 0:
                underflows[key] += 1
            else:
                residents[key] -= 1
    residents += Counter()

    updates = list(RESIDENCY_UPDATE.finditer(capture_events))
    terminal_updates = list(RESIDENCY_UPDATE.finditer(tty))
    logged_capture_residents = int(updates[-1].group("residents")) if updates else None
    capture_memory_blocked = bool(int(updates[-1].group("memory_blocked"))) if updates else None
    capture_before_available = int(updates[-1].group("before_available")) if updates else None
    capture_after_available = int(updates[-1].group("after_available")) if updates else None
    terminal_memory_blocked = (
        bool(int(terminal_updates[-1].group("memory_blocked"))) if terminal_updates else None
    )
    terminal_before_available = (
        int(terminal_updates[-1].group("before_available")) if terminal_updates else None
    )
    terminal_after_available = (
        int(terminal_updates[-1].group("after_available")) if terminal_updates else None
    )
    terminal_residents = (
        int(terminal_updates[-1].group("residents")) if terminal_updates else None
    )

    exterior = inspect_exterior(esm_path, (-2, -9), 1)
    all_references = [
        {**reference, "cell": cell_name}
        for cell_name, cell in exterior["cells"].items()
        for reference in cell.get("references", [])
    ]
    references_by_id: dict[str, list[dict[str, object]]] = defaultdict(list)
    references_by_refnum: dict[int, dict[str, object]] = {}
    for reference in all_references:
        references_by_id[normalize_id(str(reference.get("id", "")))].append(reference)
        references_by_refnum[int(reference["refnum"])] = reference

    active_refnums: set[int] = set()
    instance_match_failures: list[dict[str, object]] = []
    suspension_instance_mismatches = 0
    maximum_instance_match_error = 0.0
    for match in INSTANCE_EVENT.finditer(capture_events):
        suspension_retired = match.group("suspension_retired")
        if suspension_retired is not None:
            before = len(active_refnums)
            active_refnums = {
                refnum
                for refnum in active_refnums
                if str(references_by_refnum[refnum].get("record_type")) in {"NPC_", "CREA"}
                or normalize_id(str(references_by_refnum[refnum].get("id", "")))
                in COLLISION_SKELETON_IDS | TRANSITION_IDS
            }
            removed = before - len(active_refnums)
            if removed != int(suspension_retired):
                suspension_instance_mismatches += 1
            continue

        initial_id = match.group("initial_id")
        event = match.group("event")
        value = initial_id if initial_id is not None else match.group("event_id")
        key = normalize_id(value)
        candidates = references_by_id.get(key, [])
        if initial_id is not None:
            target_x = float(match.group("initial_x"))
            target_y = float(match.group("initial_y"))
            available = [
                reference
                for reference in candidates
                if int(reference["refnum"]) not in active_refnums
            ]
            scored = [
                (
                    math.hypot(
                        float(reference["position"][0]) - target_x,
                        float(reference["position"][1]) - target_y,
                    ),
                    reference,
                )
                for reference in available
            ]
        else:
            player_x = float(match.group("player_x"))
            player_y = float(match.group("player_y"))
            logged_distance = float(match.group("distance"))
            available = [
                reference
                for reference in candidates
                if (int(reference["refnum"]) in active_refnums) == (event == "retire")
            ]
            scored = [
                (
                    abs(
                        math.hypot(
                            float(reference["position"][0]) - player_x,
                            float(reference["position"][1]) - player_y,
                        )
                        - logged_distance
                    ),
                    reference,
                )
                for reference in available
            ]
        if not scored:
            instance_match_failures.append({"event": event or "initial", "id": value})
            continue
        error, selected = min(scored, key=lambda item: (item[0], int(item[1]["refnum"])))
        maximum_instance_match_error = max(maximum_instance_match_error, error)
        if error > 0.01:
            instance_match_failures.append(
                {"event": event or "initial", "id": value, "match_error": error}
            )
            continue
        refnum = int(selected["refnum"])
        if event == "retire":
            active_refnums.remove(refnum)
        else:
            active_refnums.add(refnum)

    expected: Counter[str] = Counter()
    expected_details: dict[str, list[dict[str, object]]] = defaultdict(list)
    for cell_name, cell in exterior["cells"].items():
        for reference in cell.get("references", []):
            x, y, z = (float(value) for value in reference["position"])
            distance = math.hypot(x - camera_x, y - camera_y)
            if distance > args.radius:
                continue
            value = str(reference.get("id", "")).strip()
            key = normalize_id(value)
            expected[key] += 1
            expected_details[key].append(
                {
                    "id": value,
                    "record_type": reference.get("record_type"),
                    "model": reference.get("model"),
                    "cell": cell_name,
                    "distance": round(distance, 6),
                    "position": [x, y, z],
                }
            )

    missing: list[dict[str, object]] = []
    for key, expected_count in expected.items():
        resident_count = residents.get(key, 0)
        missing_count = max(expected_count - resident_count, 0)
        if missing_count == 0:
            continue
        details = sorted(expected_details[key], key=lambda item: float(item["distance"]))
        missing.append(
            {
                "id": details[0]["id"],
                "expected_near_count": expected_count,
                "reconstructed_resident_count": resident_count,
                "missing_count": missing_count,
                "record_types": dict(Counter(str(item["record_type"]) for item in details)),
                "models": sorted({str(item["model"]) for item in details if item["model"]}),
                "nearest_distance": details[0]["distance"],
                "references": details,
            }
        )
    missing.sort(key=lambda item: (-int(item["missing_count"]), float(item["nearest_distance"])))
    missing_types: Counter[str] = Counter()
    for item in missing:
        for record_type, count in item["record_types"].items():
            missing_types[record_type] += int(count)

    exact_near = [
        reference
        for reference in all_references
        if math.hypot(
            float(reference["position"][0]) - camera_x,
            float(reference["position"][1]) - camera_y,
        )
        <= args.radius
    ]
    exact_missing_near = [
        reference for reference in exact_near if int(reference["refnum"]) not in active_refnums
    ]
    far_visible = []
    for reference in all_references:
        x, y, _z = (float(value) for value in reference["position"])
        dx = x - camera_x
        dy = y - camera_y
        distance = math.hypot(dx, dy)
        if not (args.radius < distance <= 4096.0) or not visible_scenery(reference):
            continue
        far_visible.append(
            {
                **reference,
                "distance": round(distance, 6),
                "view_angle_delta": round(angle_delta(math.atan2(dx, dy), camera_yaw), 6),
                "resident": int(reference["refnum"]) in active_refnums,
            }
        )
    far_visible_in_view = [
        reference for reference in far_visible if abs(float(reference["view_angle_delta"])) <= 0.75
    ]
    resident_far_visible = [reference for reference in far_visible if reference["resident"]]
    resident_far_outside_view = [
        reference
        for reference in resident_far_visible
        if abs(float(reference["view_angle_delta"])) > 0.75
    ]
    resident_far_outside_retention = [
        reference
        for reference in resident_far_visible
        if abs(float(reference["view_angle_delta"])) > 1.0
    ]
    missing_far_visible = [reference for reference in far_visible if not reference["resident"]]
    missing_far_visible_in_view = [
        reference for reference in far_visible_in_view if not reference["resident"]
    ]
    missing_far_visible_in_view.sort(key=lambda item: float(item["distance"]))
    missing_far_types = Counter(
        str(reference.get("record_type")) for reference in missing_far_visible_in_view
    )

    report = {
        "schema_version": 1,
        "work_package": args.work_package,
        "purpose": "Reconcile capture-time WP1125 residents and visible mid-distance omissions",
        "tty": str(tty_path),
        "esm": str(esm_path),
        "camera": [camera_x, camera_y, camera_z],
        "camera_yaw": camera_yaw,
        "radius": args.radius,
        "event_counts": dict(event_counts),
        "reconstructed_resident_count": sum(residents.values()),
        "logged_capture_resident_count": logged_capture_residents,
        "capture_residency_update": {
            "memory_blocked": capture_memory_blocked,
            "before_activation_available_bytes": capture_before_available,
            "after_available_bytes": capture_after_available,
            "activation_memory_floor_bytes": 8 * 1024 * 1024,
            "shortfall_bytes": max(8 * 1024 * 1024 - (capture_before_available or 0), 0),
        },
        "terminal_residency_update": {
            "residents": terminal_residents,
            "memory_blocked": terminal_memory_blocked,
            "before_activation_available_bytes": terminal_before_available,
            "after_available_bytes": terminal_after_available,
            "activation_memory_floor_bytes": 8 * 1024 * 1024,
            "shortfall_bytes": max(8 * 1024 * 1024 - (terminal_before_available or 0), 0),
        },
        "resident_reconstruction_exact": sum(residents.values()) == logged_capture_residents,
        "retirement_underflow_count": sum(underflows.values()),
        "retirement_underflows": dict(underflows),
        "suspension_retirement_mismatch_count": suspension_retirement_mismatches,
        "owned_near_reference_count": sum(expected.values()),
        "owned_near_reference_id_count": len(expected),
        "missing_near_reference_count": sum(int(item["missing_count"]) for item in missing),
        "missing_near_reference_id_count": len(missing),
        "missing_near_record_types": dict(missing_types),
        "missing_near_references": missing,
        "exact_instance_reconstruction": {
            "active_reference_count": len(active_refnums),
            "matches_logged_capture_resident_count": len(active_refnums) == logged_capture_residents,
            "match_failure_count": len(instance_match_failures),
            "match_failures": instance_match_failures,
            "maximum_match_error": maximum_instance_match_error,
            "suspension_mismatch_count": suspension_instance_mismatches,
            "exact_near_reference_count": len(exact_near),
            "exact_missing_near_reference_count": len(exact_missing_near),
            "exact_missing_near_references": exact_missing_near,
        },
        "far_visible_audit": {
            "radius": 4096.0,
            "view_half_angle_radians": 0.75,
            "eligible_reference_count": len(far_visible),
            "resident_reference_count": len(far_visible) - len(missing_far_visible),
            "resident_outside_view_count": len(resident_far_outside_view),
            "retention_half_angle_radians": 1.0,
            "resident_outside_retention_count": len(resident_far_outside_retention),
            "missing_reference_count": len(missing_far_visible),
            "in_view_reference_count": len(far_visible_in_view),
            "in_view_resident_reference_count": (
                len(far_visible_in_view) - len(missing_far_visible_in_view)
            ),
            "in_view_missing_reference_count": len(missing_far_visible_in_view),
            "in_view_missing_record_types": dict(missing_far_types),
            "nearest_in_view_missing_references": missing_far_visible_in_view[:40],
        },
        "claims": {
            "single_player_start_to_visible_world_gate_complete": False,
            "tes3mp_start_to_visible_world_gate_complete": False,
            "physical_ps3_evidence": False,
        },
    }
    if args.output:
        output = args.output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1126_RESIDENCY_AUDIT reconstructed={report['reconstructed_resident_count']}/"
        f"{logged_capture_residents} near={report['owned_near_reference_count']} "
        f"missing={report['missing_near_reference_count']} ids={report['missing_near_reference_id_count']} "
        f"underflow={report['retirement_underflow_count']}"
    )
    for item in missing[:20]:
        print(
            f"MISSING id={item['id']} count={item['missing_count']} "
            f"resident={item['reconstructed_resident_count']} "
            f"type={','.join(item['record_types'])} distance={item['nearest_distance']}"
        )
    far = report["far_visible_audit"]
    print(
        f"WP1126_INSTANCE_AUDIT active={len(active_refnums)}/{logged_capture_residents} "
        f"failures={len(instance_match_failures)} error={maximum_instance_match_error:.6f} "
        f"exact_near_missing={len(exact_missing_near)} "
        f"far_view_missing={far['in_view_missing_reference_count']}/"
        f"{far['in_view_reference_count']}"
    )
    for reference in missing_far_visible_in_view[:20]:
        print(
            f"MISSING_FAR id={reference['id']} refnum={reference['refnum']} "
            f"type={reference['record_type']} distance={reference['distance']} "
            f"angle={reference['view_angle_delta']}"
        )
    passed = (
        report["resident_reconstruction_exact"]
        and len(active_refnums) == logged_capture_residents
        and not instance_match_failures
        and suspension_instance_mismatches == 0
        and terminal_memory_blocked is True
        and terminal_before_available is not None
        and terminal_before_available < 8 * 1024 * 1024
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
