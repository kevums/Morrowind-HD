#!/usr/bin/env python3
"""Verify the WP994 PS3 NIF compound DBVT bypass A/B."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import verify_owned_goty_collision_query_rpcs3_wp992 as wp992
import verify_owned_goty_compound_child_rpcs3_wp993 as wp993


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = (
    "203f6962e86c655008d6348a491cc5938328b33137bf8cf16276a2a6cd5ea313"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "85fe3628b8c8d0ed16cb6ff3037f52e20fc43f0b6022cdec216d2eba5246e075"
)
EXPECTED_EXPORT_SHA256 = wp993.EXPECTED_EXPORT_SHA256
COLLISION_TRACE_NAME = "collision-query-trace.txt"
COMPOUND_TRACE_NAME = "compound-child-trace.txt"
WP992_VERIFICATION = (
    ROOT
    / "reports/runtime/wp992-collision-query-rpcs3-0001/"
    "collision-query-verification.json"
)
WP993_VERIFICATION = (
    ROOT
    / "reports/runtime/wp993-compound-child-rpcs3-0001/"
    "compound-child-verification.json"
)
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp994-ps3-disable-nif-compound-dbvt.patch"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def event_map(records: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    result: dict[str, list[dict[str, str]]] = {}
    for record in records:
        result.setdefault(record["event"], []).append(record)
    return result


def by_mode(records: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {record["mode"]: record for record in records}


def finite(record: dict[str, str], key: str) -> float:
    value = float(record[key])
    if not math.isfinite(value):
        raise ValueError(f"non-finite {key} at line {record['_line']}")
    return value


def hit_summary(record: dict[str, str]) -> dict[str, object]:
    hit = int(record["hit"], 10) == 1
    return {
        "hit": hit,
        "hit_id": record["hit_id"] if hit else None,
        "hit_group": int(record["hit_group"], 10) if hit else None,
        "hit_mask": int(record["hit_mask"], 10) if hit else None,
        "fraction": finite(record, "fraction"),
        "hit_position": [finite(record, f"hit_{axis}") for axis in "xyz"]
        if hit
        else None,
        "normal": [finite(record, f"normal_{axis}") for axis in "xyz"]
        if hit
        else None,
    }


def classify(
    compound_summary: dict[str, str],
    rays: dict[str, dict[str, str]],
    sweeps: dict[str, dict[str, str]],
    result: dict[str, str],
) -> str:
    if int(compound_summary["dynamic_tree"], 10) != 0:
        return "ps3_nif_compound_dynamic_tree_still_present"
    required_rays = {
        "global_world_short",
        "global_all_short",
        "direct_target_down",
        "direct_target_up",
        "global_world_full",
    }
    if set(rays) != required_rays or not all(
        int(rays[mode]["hit"], 10) == 1 for mode in required_rays
    ):
        return "compound_linear_fallback_ray_repair_incomplete"
    if int(sweeps["direct_target_actor"]["hit"], 10) != 1:
        return "compound_linear_fallback_actor_sweep_repair_incomplete"
    if finite(result, "result_z") < 250.0:
        return "compound_queries_repaired_but_production_placement_not_supported"
    return "ps3_nif_compound_linear_fallback_repairs_shipwreck_queries_and_placement"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    collision_trace_path = evidence_dir / COLLISION_TRACE_NAME
    compound_trace_path = evidence_dir / COMPOUND_TRACE_NAME
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    required_paths = (
        collision_trace_path,
        compound_trace_path,
        result_path,
        tty_path,
        wp993.EXPORT_PATH,
        WP992_VERIFICATION,
        WP993_VERIFICATION,
        OVERLAY,
    )
    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    overlay = OVERLAY.read_text(encoding="utf-8")
    exported = json.loads(wp993.EXPORT_PATH.read_text(encoding="utf-8"))
    before992 = json.loads(WP992_VERIFICATION.read_text(encoding="utf-8"))
    before993 = json.loads(WP993_VERIFICATION.read_text(encoding="utf-8"))

    collision_records = wp992.parse_trace(collision_trace_path)
    compound_records = wp993.parse_trace(compound_trace_path)
    collision_events = event_map(collision_records)
    compound_events = event_map(compound_records)
    proxies = collision_events.get("proxy", [])
    collision_results = collision_events.get("result", [])
    compound_summaries = compound_events.get("summary", [])
    compound_results = compound_events.get("result", [])
    children = compound_events.get("child", [])
    triangles = [
        record
        for record in compound_events.get("triangle", [])
        if record.get("phase") == "full"
    ]
    rays = by_mode(collision_events.get("ray", []))
    sweeps = by_mode(collision_events.get("sweep", []))
    proxy = proxies[0] if len(proxies) == 1 else {}
    collision_result = collision_results[0] if len(collision_results) == 1 else {}
    compound_summary = compound_summaries[0] if len(compound_summaries) == 1 else {}
    compound_result = compound_results[0] if len(compound_results) == 1 else {}
    child_by_index = {int(record["index"], 10): record for record in children}
    candidate_keys = {
        (int(record["expected_block"], 10), int(record["triangle"], 10))
        for record in triangles
        if int(record["candidate"], 10) == 1
    }
    comparison = wp993.selected_static_comparison(triangles, exported)

    required_ray_modes = {
        "global_world_short",
        "global_all_short",
        "direct_target_down",
        "direct_target_up",
        "global_world_full",
    }
    required_sweep_modes = {"global_actor", "direct_target_actor"}
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-994"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("compound_dbvt_bypass_ps3_only") is True
        and stage.get("compound_dbvt_bypass_release_default") is True
        and stage.get("compound_dbvt_bypass_expected_dynamic_tree") is False
        and stage.get("collision_behavior_changed") is True
        and stage.get("physical_hardware_target") is False
        and "wp992-collision-query-trace.enabled" in stage.get("enabled_sentinels", [])
        and "wp993-compound-child-trace.enabled" in stage.get("enabled_sentinels", [])
    )
    checks["ordinary_door_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_destination_grid_matched") is True
        and base.get("wp961_post_transition_frame_world_draws", 0) > 0
        and base.get("cell_enomem_lines") == 0
        and base.get("fatal_lines") == 0
    )
    checks["complete_trace_record_sets"] = (
        len(collision_records) == 9
        and len(proxies) == 1
        and len(collision_results) == 1
        and set(rays) == required_ray_modes
        and set(sweeps) == required_sweep_modes
        and len(compound_records) == 29
        and len(compound_summaries) == 1
        and len(compound_results) == 1
        and len(children) == 22
        and len(triangles) == 5
    )
    checks["proxy_filter_and_bounds_unchanged"] = bool(proxy) and (
        int(proxy["target"], 10) == 1
        and int(proxy["shape"], 10) == 1
        and int(proxy["proxy"], 10) == 1
        and int(proxy["group"], 10) == 1
        and int(proxy["mask"], 10) == 28
        and int(proxy["compound"], 10) == 1
        and int(proxy["children"], 10) == 22
        and max(
            abs(finite(proxy, f"shape_{side}_{axis}") - expected)
            for side, values in (
                ("min", wp992.RUNTIME_AABB_MIN),
                ("max", wp992.RUNTIME_AABB_MAX),
            )
            for axis, expected in zip("xyz", values)
        )
        <= 0.001
    )
    checks["dynamic_tree_disabled_children_unchanged"] = bool(compound_summary) and (
        int(compound_summary["valid"], 10) == 1
        and int(compound_summary["children"], 10) == 22
        and int(compound_summary["dynamic_tree"], 10) == 0
        and int(compound_summary["triangles_full"], 10) == 530
        and int(compound_summary["direct_down_hits"], 10) == 2
        and int(compound_summary["direct_up_hits"], 10) == 2
        and set(child_by_index) == set(range(22))
        and all(
            int(child_by_index[index]["expected_block"], 10)
            == wp993.EXPECTED_BLOCKS[index]
            and int(child_by_index[index]["triangles_full"], 10)
            == wp993.EXPECTED_TRIANGLE_COUNTS[index]
            for index in range(22)
        )
    )
    checks["loaded_geometry_matches_wp993"] = (
        sha256_file(wp993.EXPORT_PATH) == EXPECTED_EXPORT_SHA256
        and candidate_keys == wp993.WP991_SHORT_RAY_CANDIDATES
        and comparison["local_max_absolute_error"] is not None
        and comparison["local_max_absolute_error"] <= 0.000031
        and comparison["world_max_absolute_error"] is not None
        and comparison["world_max_absolute_error"] <= 0.000031
    )
    checks["compound_rays_repaired"] = set(rays) == required_ray_modes and all(
        int(rays[mode]["hit"], 10) == 1
        and rays[mode]["hit_id"] == "ex_de_shipwreck"
        and int(rays[mode]["hit_group"], 10) == 1
        for mode in required_ray_modes
    ) and (
        abs(finite(rays["direct_target_down"], "hit_z") - 319.013918) <= 0.001
        and abs(finite(rays["direct_target_up"], "hit_z") - 289.412449) <= 0.001
    )
    checks["actor_sweeps_repaired"] = set(sweeps) == required_sweep_modes and all(
        int(sweeps[mode]["hit"], 10) == 1
        and sweeps[mode]["hit_id"] == "ex_de_shipwreck"
        and int(sweeps[mode]["hit_group"], 10) == 1
        and abs(finite(sweeps[mode], "hit_z") - 330.934229) <= 0.001
        for mode in required_sweep_modes
    )
    checks["production_placement_repaired"] = bool(collision_result) and bool(
        compound_result
    ) and (
        abs(finite(collision_result, "result_z") - 331.934204) <= 0.001
        and abs(finite(compound_result, "result_z") - 331.934204) <= 0.001
        and finite(collision_result, "result_z") > 250.0
    )
    checks["before_after_baselines_accepted"] = (
        before992.get("passed") is True
        and before992.get("classification")
        == "direct_shipwreck_ray_and_actor_sweep_narrowphase_miss"
        and before993.get("passed") is True
        and before993.get("classification")
        == "compound_dynamic_tree_misses_directly_hittable_children"
        and before993.get("summary", {}).get("dynamic_tree") == 1
        and before993.get("movement_solver", {}).get("result", [None, None, None])[2]
        == -83.133606
    )
    checks["static_ps3_only_two_site_contract"] = (
        "#if defined(__PSL1GHT__)" in overlay
        and "constexpr bool enableNifCompoundDynamicAabbTree = false;" in overlay
        and "constexpr bool enableNifCompoundDynamicAabbTree = true;" in overlay
        and overlay.count("new btCompoundShape(enableNifCompoundDynamicAabbTree)") == 3
        and "components/nifbullet/bulletnifloader.cpp" in overlay
        and "components/resource/bulletshape.cpp" in overlay
        and "btCollisionWorld.cpp" not in overlay
    )
    checks["traces_mirrored_to_tty"] = (
        wp992.PREFIX in tty and wp993.PREFIX in tty
    )
    checks["no_fatal_or_allocation_failure"] = not any(
        marker.casefold() in tty.casefold()
        for marker in (
            "OPENMW_PS3_FATAL",
            "Segmentation fault",
            "Unhandled exception",
            "std::bad_alloc",
        )
    )

    complete = bool(compound_summary) and bool(collision_result)
    classification = (
        classify(compound_summary, rays, sweeps, collision_result)
        if complete
        else "incomplete_wp994_compound_dbvt_ab"
    )
    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-994",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": classification,
        "evidence": str(evidence_dir),
        "collision_trace": str(collision_trace_path),
        "collision_trace_sha256": sha256_file(collision_trace_path),
        "collision_trace_records": len(collision_records),
        "compound_trace": str(compound_trace_path),
        "compound_trace_sha256": sha256_file(compound_trace_path),
        "compound_trace_records": len(compound_records),
        "proxy": {
            "world_index": int(proxy["world_index"], 10),
            "world_objects": int(proxy["world_objects"], 10),
            "group": int(proxy["group"], 10),
            "mask": int(proxy["mask"], 10),
            "children": int(proxy["children"], 10),
        }
        if proxy
        else None,
        "compound": {
            "dynamic_tree_before": before993.get("summary", {}).get("dynamic_tree"),
            "dynamic_tree_after": int(compound_summary["dynamic_tree"], 10),
            "children": int(compound_summary["children"], 10),
            "triangles": int(compound_summary["triangles_full"], 10),
            "direct_child_down_hits": int(compound_summary["direct_down_hits"], 10),
            "direct_child_up_hits": int(compound_summary["direct_up_hits"], 10),
            "candidate_keys": [list(value) for value in sorted(candidate_keys)],
            "local_vertex_max_absolute_error": comparison["local_max_absolute_error"],
            "world_vertex_max_absolute_error": comparison["world_max_absolute_error"],
        }
        if compound_summary
        else None,
        "rays": {mode: hit_summary(rays[mode]) for mode in sorted(rays)},
        "sweeps": {mode: hit_summary(sweeps[mode]) for mode in sorted(sweeps)},
        "movement_solver": {
            "before": before993.get("movement_solver", {}).get("result"),
            "after": [
                finite(collision_result, f"result_{axis}") for axis in "xyz"
            ],
        }
        if collision_result
        else None,
        "production_collision_behavior_changed": True,
        "mesh_transform_filter_or_placement_algorithm_changed": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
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
