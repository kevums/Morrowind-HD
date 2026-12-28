#!/usr/bin/env python3
"""Verify restored nearby terrain submissions separately from the capture smoke gate."""
import argparse
import json
import re
from pathlib import Path

from analyze_nearby_baseline_wp1297 import analyze, inspect_census, sha


def records(text, marker):
    return [dict(re.findall(r"(\w+)=([^ ]+)", line)) for line in text.splitlines()
            if line.startswith(marker + " ")]


def integer(row, key, default=-1):
    try:
        return int(row.get(key, ""), 0)
    except ValueError:
        return default


def inspect_routing(tty):
    census = inspect_census(tty)
    main = [r for r in census["passes"] if r.get("schema") == "2" and r.get("main_scene") == "1"
            and r.get("camera_name") == "SceneCam" and r.get("active") == "1" and r.get("perspective") == "1"]
    samples = {r.get("sample") for r in main}
    frames = {r.get("frame") for r in main}
    rejections = [r for r in records(tty, "OPENMW_PS3_WP1298_RENDER_REJECTION") if r.get("sample") in samples]
    routes = records(tty, "OPENMW_PS3_WP1300_TERRAIN_TEXTURE_ROUTE")
    details = records(tty, "OPENMW_PS3_WP1299_REJECTED_LEAF")

    def valid_route(row):
        unit = integer(row, "depth_unit")
        return (row.get("schema") == "1" and 1 < unit < 64 and integer(row, "native_mask") == 3
                and integer(row, "source_mask") == (3 | (1 << unit)) and row.get("frame") in frames)

    checks = {
        "sixteen_distinct_main_frames": len(main) == len(frames) == 16,
        "all_twenty_one_blend_draws_submitted": bool(main) and all(integer(r, "terrain_blend") == 21 for r in main),
        "other_nearby_draw_categories_retained": bool(main) and all(integer(r, "terrain_base") == 10
            and integer(r, "water") == 1 and integer(r, "sky") == 3 and integer(r, "other") >= 10 for r in main),
        "no_lowering_skips": bool(main) and all(integer(r, "skipped") == 0 for r in main),
        "no_new_rejection_count": bool(main) and all(0 <= integer(r, "rejected") <= 3 for r in main),
        "no_extra_texture_unit_rejections": not any(integer(r, "reason") == 18 for r in rejections),
        "bounded_valid_depth_routes": 1 <= len(routes) <= 8 and all(valid_route(r) for r in routes),
        "rejection_details_after_terrain_readiness": 1 <= len(details) <= 32
            and all(r.get("frame") in frames for r in details),
        "census_submission_accounting_valid": all(census["checks"].values()),
    }
    return {"checks": checks, "main_passes": main, "normalization_records": routes,
            "main_rejections": rejections, "rejection_detail_count": len(details),
            "passed": all(checks.values())}


def inspect_weighted_base(tty):
    result = inspect_routing(tty)
    main = result["main_passes"]
    config = records(tty, "OPENMW_PS3_WP1301_WEIGHTED_TERRAIN_BASE")
    result["checks"]["ten_weighted_base_draws_replace_unweighted_base"] = bool(main) and all(
        integer(row, "terrain_weighted_base") == integer(row, "terrain_base") == 10 for row in main)
    result["checks"]["weighted_base_source_contract"] = len(config) == 1 and all(
        config[0].get(key) == value for key, value in {
            "schema": "1", "enabled": "1", "blendmap_unit": "1", "src": "src_alpha",
            "dst": "zero", "depth": "lequal", "legacy_opaque_override": "0"}.items())
    result["weighted_base_config"] = config
    result["passed"] = all(result["checks"].values())
    return result


def inspect_blend_lighting(tty):
    result = inspect_weighted_base(tty)
    config = records(tty, "OPENMW_PS3_WP1303_TERRAIN_BLEND_BRANCH_FREE")
    result["checks"]["branch_free_blend_submission_contract"] = len(config) == 1 and config[0] == {
        "schema": "1", "point_slots": "7", "dynamic_branch": "0", "directional_specular": "1",
        "point_specular": "0", "blendmap": "1", "vertex_alpha": "1", "submitted": "1"}
    result["blend_lighting_config"] = config
    result["passed"] = all(result["checks"].values())
    return result


def inspect_initial_skip(tty):
    result = inspect_blend_lighting(tty)
    skips = records(tty, "OPENMW_PS3_WP1304_FIRST_TERRAIN_SKIP")
    states = records(tty, "OPENMW_PS3_WP1304_FRAME_STATE_REJECTION")
    main = result["main_passes"]
    first = main[0] if main else {}
    expected_skips = integer(first, "skipped")
    captured = (len(skips) == 1 and skips[0].get("frame") == first.get("frame")
                and all(skips[0].get(k) == v for k, v in {
                    "schema": "1", "main_scene": "1", "main_terrain_frames_before": "0", "complete": "1"}.items())
                and integer(skips[0], "skipped_total") == expected_skips
                and 1 <= integer(skips[0], "ordinal") <= integer(first, "emitted")
                and integer(skips[0], "accepted") in (0, 1)
                and integer(skips[0], "resource_visited") >= 0
                and integer(skips[0], "resource_skipped") >= 0
                and all(key in skips[0] for key in ("resource_status", "backend_last_reason", "mapping_status",
                    "route", "simple_water", "count", "vertices", "geometry_name", "texture_name", "program_name")))
    result["checks"]["initial_skip_record_corresponds_to_census"] = bool(main) and (
        captured if expected_skips > 0 else expected_skips == 0 and not skips)
    def valid_state(row):
        try:
            vectors = all(len(row[key].split(",")) == count and all(
                bool(value) and isinstance(float(value), float) for value in row[key].split(","))
                for key, count in (("old_ambient", 4), ("new_ambient", 4), ("old_fog", 6),
                                   ("new_fog", 6), ("old_shadow", 4), ("new_shadow", 4)))
            return (row.get("schema") == "1" and integer(row, "frame") > 0
                    and row.get("cause") in ("inactive", "state_locked") and vectors)
        except (KeyError, ValueError):
            return False
    result["checks"]["frame_state_failure_trace_bounded_and_complete"] = len(states) <= 8 and all(
        integer(row, "sample") == index and valid_state(row) for index, row in enumerate(states, 1))
    result["initial_skip_records"] = skips
    result["frame_state_rejections"] = states
    result["initial_skip_reproduced"] = expected_skips > 0
    result["frame_state_rejection_on_initial_main_frame"] = any(row.get("frame") == first.get("frame") for row in states)
    result["passed"] = all(result["checks"].values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--expected-eboot", required=True)
    parser.add_argument("--work-package", type=int,
                        help="Evidence package number; rendering checks still follow the selected audit mode")
    parser.add_argument("--weighted-base", action="store_true",
                        help="Audit the WP1301 replacement of the unweighted first terrain pass")
    parser.add_argument("--branch-free-blend", action="store_true",
                        help="Audit WP1303 blend lighting while retaining all weighted terrain gates")
    parser.add_argument("--first-skip", action="store_true",
                        help="Audit WP1304 initial skipped-draw evidence without relaxing the rendering gates")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}", args.expected_eboot):
        parser.error("Expected EBOOT must be a lowercase SHA-256")
    stage, evidence = args.stage.resolve(), args.evidence.resolve()
    weighted = args.weighted_base or args.branch_free_blend or args.first_skip
    package = "1304" if args.first_skip else ("1303" if args.branch_free_blend else ("1301" if weighted else "1300"))
    if args.work_package is not None:
        if args.work_package <= 0:
            parser.error("Work package must be positive")
        package = str(args.work_package)
    output = evidence / f"wp{package}-terrain-routing-result.json"
    if output.exists():
        raise FileExistsError("Refusing to overwrite terrain routing evidence")
    base_path = evidence / f"wp{package}-nearby-result.json"
    base = json.loads(base_path.read_text(encoding="utf-8"))
    checked = analyze(stage, evidence, base["base_runner_exit_code"], expected_eboot=args.expected_eboot,
                      expected_work_package=f"WP-{package}-NEARBY-RENDER-CENSUS", census=True)
    inspect = inspect_initial_skip if args.first_skip else (inspect_blend_lighting if args.branch_free_blend
              else (inspect_weighted_base if weighted else inspect_routing))
    result = inspect((evidence / "TTY.log").read_text(encoding="utf-8", errors="replace"))
    result["checks"]["nearby_capture_audit_revalidated"] = checked["passed"] and base["passed"] \
        and checked["checks"] == base["checks"] and all(checked[key] == base.get(key) for key in (
            "eboot_sha256", "stage_result_sha256", "inherited_result_sha256", "record_audit_sha256",
            "tty_sha256", "rpcs3_log_sha256", "late_readback"))
    result.update({"schema_version": 1, "work_package": f"WP-{package}-TERRAIN-ROUTING-RPCS3",
        "eboot_sha256": args.expected_eboot, "nearby_analysis_sha256": sha(base_path),
        "tty_sha256": checked["tty_sha256"], "passed": all(result["checks"].values()),
        "visual_correctness_validated": False, "all_nearby_categories_validated": False,
        "frame_cost_validated": False, "physical_ps3_evidence": False, "production_baseline_promoted": False,
        "scope": ("Ten weighted base replacements and twenty-one additional layers in this coast fixture. "
                  if weighted else "Twenty-one nearby terrain blend submissions restored in this coast fixture. ") +
                 "Requires separate image review; not complete nearby gameplay, animation or FPS validation."})
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "checks": result["checks"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
