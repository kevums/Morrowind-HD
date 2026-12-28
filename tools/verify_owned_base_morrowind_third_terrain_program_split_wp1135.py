#!/usr/bin/env python3
"""Verify the WP1134/1135 third-layer program split and safe subset."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from verify_owned_base_morrowind_terrain_blend_isolation_wp1133 import (
    CENSUS,
    frame_metrics,
    last_match,
)


ROOT = Path(__file__).resolve().parents[1]
SECOND = ROOT / "reports/runtime/wp1133-base-morrowind-second-terrain-blend-census-rpcs3-0001"
COMBINED = ROOT / "reports/runtime/wp1132-base-morrowind-complete-terrain-blends-rpcs3-0001"
EXACT = ROOT / "reports/runtime/wp1134-base-morrowind-third-exact-rpcs3-0002"
WRITE_NORMALS = ROOT / "reports/runtime/wp1135-base-morrowind-third-write-normals-rpcs3-0001"
EXACT_STAGE = ROOT / "artifacts/diagnostics/wp1134-owned-base-morrowind-third-exact-rpcs3-v1"
WRITE_NORMALS_STAGE = ROOT / "artifacts/diagnostics/wp1135-owned-base-morrowind-third-write-normals-rpcs3-v1"
REPORT = ROOT / "reports/renderer/wp1135-third-terrain-program-split.json"
EBOOT_SHA256 = "2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_run(path: Path, late_name: str) -> tuple[dict[str, object], str, tuple[int | str, ...], dict[str, int | str]]:
    result = json.loads((path / "result.json").read_text(encoding="utf-8-sig"))
    tty = (path / "TTY.log").read_text(encoding="utf-8", errors="replace")
    return result, tty, last_match(CENSUS, tty), frame_metrics(path / late_name)


def route_complete(result: dict[str, object]) -> bool:
    return (
        result["wp1055_stage_matched"]
        and result["renderer_handoff_ready"]
        and result["required_content_loaded"]
        and result["new_game_start_observed"]
        and result["cell_activation_observed"]
        and result["native_world_active_observed"]
        and result["native_world_present_world_draws"] == 469
        and result["native_world_present_geometry_uploads"] == 208
        and result["wp1055_complete_count"] == 1
        and result["wp1055_failure_count"] == 0
    )


def main() -> int:
    second_result, _, second_census, second_frame = load_run(
        SECOND, "guest-door-transition-frame.ppm"
    )
    combined_result, _, combined_census, combined_frame = load_run(
        COMBINED, "guest-door-transition-frame.ppm"
    )
    exact_result, exact_tty, exact_census, exact_frame = load_run(
        EXACT, "openmw_ps3_wp961_door_transition_frame.ppm"
    )
    normals_result, normals_tty, normals_census, normals_frame = load_run(
        WRITE_NORMALS, "openmw_ps3_wp961_door_transition_frame.ppm"
    )
    exact_stage = json.loads((EXACT_STAGE / "result.json").read_text(encoding="utf-8"))
    normals_stage = json.loads(
        (WRITE_NORMALS_STAGE / "result.json").read_text(encoding="utf-8")
    )
    exact_increment = int(exact_census[6]) - int(second_census[6])
    normals_increment = int(normals_census[6]) - int(second_census[6])
    combined_increment = int(combined_census[6]) - int(second_census[6])
    exact_config = re.findall(
        r"(?m)^OPENMW_PS3_WP1134_TERRAIN_BLEND_THIRD_PROGRAM_CONFIG "
        r"schema=1 exact=1 write_normals=0 valid=1$",
        exact_tty,
    )
    normals_config = re.findall(
        r"(?m)^OPENMW_PS3_WP1134_TERRAIN_BLEND_THIRD_PROGRAM_CONFIG "
        r"schema=1 exact=0 write_normals=1 valid=1$",
        normals_tty,
    )
    checks = {
        "ab_uses_same_new_executable": exact_result["eboot_sha256"]
        == normals_result["eboot_sha256"]
        == EBOOT_SHA256,
        "stage_classes_are_mutually_exclusive": exact_stage["wp1134_third_layer_program_class"]
        == "exact"
        and normals_stage["wp1134_third_layer_program_class"] == "write-normals",
        "stage_manifests_are_pinned": sha256(EXACT_STAGE / "PAYLOAD-SHA256SUMS")
        == "530993a28652d6c7725d69391381185706f670ea6dbc8746ae9ba620afb8f96d"
        and sha256(WRITE_NORMALS_STAGE / "PAYLOAD-SHA256SUMS")
        == "6af547fa67fc3210a9c7184984411a73c51d6ee78adaed0b0a7eff6566c9a316",
        "exact_selector_confirmed": len(exact_config) == 1,
        "write_normals_selector_confirmed": len(normals_config) == 1,
        "first_two_layers_preserved": second_census[6] == 54
        and exact_census[:3] == normals_census[:3] == second_census[:3],
        "exact_class_adds_six": exact_census[6] == 60 and exact_increment == 6,
        "write_normals_class_adds_eight": normals_census[6] == 62
        and normals_increment == 8,
        "split_accounts_for_all_fourteen_third_layer_draws": exact_increment
        + normals_increment
        == combined_increment
        == 14,
        "exact_alone_is_visually_safe": exact_frame["saturated_sky_streak_pixels"] == 0,
        "write_normals_alone_is_visually_safe": normals_frame["saturated_sky_streak_pixels"]
        == 0,
        "combined_classes_reproduce_interaction_artifact": combined_frame[
            "saturated_sky_streak_pixels"
        ]
        == 128,
        "write_normals_is_larger_safe_subset": normals_increment > exact_increment,
        "write_normals_late_frame_is_populated": normals_frame["nonblack"] > 920000
        and normals_frame["world_nonblack"] > 690000,
        "both_routes_complete": route_complete(exact_result) and route_complete(normals_result),
        "no_fatal_or_allocation_failure": exact_result["fatal_lines"] == 0
        and normals_result["fatal_lines"] == 0
        and exact_result["cell_enomem_lines"] == 0
        and normals_result["cell_enomem_lines"] == 0
        and exact_result["wp1055_std_bad_alloc_count"] == 0
        and normals_result["wp1055_std_bad_alloc_count"] == 0,
        "write_normals_cadence_within_one_percent": normals_result[
            "wp1055_sim_fps_average"
        ]
        >= second_result["wp1055_sim_fps_average"] * 0.99,
        "emulator_timeout_is_not_presented_as_route_failure": exact_result["timed_out"]
        and normals_result["timed_out"]
        and exact_result["wp1055_complete_count"] == 1
        and normals_result["wp1055_complete_count"] == 1,
        "claim_boundary_preserved": not exact_stage["physical_ps3_evidence"]
        and not normals_stage["physical_ps3_evidence"]
        and not exact_stage["single_player_start_to_visible_world_gate_complete"]
        and not normals_stage["single_player_start_to_visible_world_gate_complete"]
        and not exact_stage["tes3mp_start_to_visible_world_gate_complete"]
        and not normals_stage["tes3mp_start_to_visible_world_gate_complete"],
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1135",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "same_executable_ab": True,
        "physical_ps3_evidence": False,
        "baseline": {
            "terrain_blend_submitted": second_census[6],
            "simulation_fps_average": second_result["wp1055_sim_fps_average"],
            "frame": second_frame,
        },
        "exact_only": {
            "evidence": str(EXACT.relative_to(ROOT)),
            "terrain_blend_submitted": exact_census[6],
            "third_layer_increment": exact_increment,
            "simulation_fps_average": exact_result["wp1055_sim_fps_average"],
            "frame": exact_frame,
            "decision": "safe alone but keep fail-closed because it is the smaller subset",
        },
        "write_normals_only": {
            "evidence": str(WRITE_NORMALS.relative_to(ROOT)),
            "terrain_blend_submitted": normals_census[6],
            "third_layer_increment": normals_increment,
            "simulation_fps_average": normals_result["wp1055_sim_fps_average"],
            "frame": normals_frame,
            "decision": "promote as the larger independently safe subset",
        },
        "combined": {
            "terrain_blend_submitted": combined_census[6],
            "third_layer_increment": combined_increment,
            "simulation_fps_average": combined_result["wp1055_sim_fps_average"],
            "frame": combined_frame,
            "decision": "reject because the two program classes interact to create 128 streak pixels",
        },
        "decision": "promote only the write-normals third-layer class; keep exact third-layer and all fourth-or-deeper leaves fail-closed",
        "reset_integrity": {
            "prepared_source_corruption_observed": False,
            "previous_raw_executable_sha256_preserved_before_rebuild": "8dd6fad9e2a581a30dd1c7d6af0cfdffee713378ecf1795ba6425e670a6ee2e2",
            "new_raw_executable_sha256": "f979ee619a3df9f323bd74ea3195a5029f698b29d6e8c0c205f0eaaeae55008f",
            "conclusion": "Codex restart did not corrupt the source or prior build; grey horizon is an unresolved renderer coverage gap",
        },
        "remaining_gaps": [
            "exact and write-normals third-layer classes cannot be enabled together without overlap artifacts",
            "nine fourth-or-deeper terrain-blend leaves remain fail-closed",
            "pale far horizon and native sky route remain incomplete",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains a separate parked gate",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1135_THIRD_TERRAIN_PROGRAM_SPLIT passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"exact={exact_census[6]}/77 normals={normals_census[6]}/77 "
        f"streaks={exact_frame['saturated_sky_streak_pixels']}/"
        f"{normals_frame['saturated_sky_streak_pixels']}/"
        f"{combined_frame['saturated_sky_streak_pixels']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
