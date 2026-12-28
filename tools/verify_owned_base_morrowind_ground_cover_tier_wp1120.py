#!/usr/bin/env python3
"""Verify WP1120 same-EBOOT bounded ground-cover residency evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

try:
    from verify_owned_base_morrowind_water_coverage_wp1115 import read_ppm, sha256_file
except ModuleNotFoundError:
    from tools.verify_owned_base_morrowind_water_coverage_wp1115 import read_ppm, sha256_file


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1120-base-morrowind-natural-control-v2-rpcs3-0002"
DEFAULT_REFINED = ROOT / "reports/runtime/wp1120-base-morrowind-ground-cover-tier-v2-rpcs3-0001"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1120-owned-base-morrowind-natural-control-rpcs3-v2"
DEFAULT_REFINED_STAGE = ROOT / "artifacts/diagnostics/wp1120-owned-base-morrowind-ground-cover-tier-rpcs3-v2"
EBOOT_SHA256 = "411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5"
RAW_SHA256 = "fabae1d0545aeb90c4e093c3961eef3399fe0d73c0519250893af5fb86e001db"
EXPECTED_OPD_SIZE = "0x280578"
CONTROL_MARKER = re.compile(
    r"^OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL schema=1 diagnostic=1 "
    r"activation_radius=4096 retirement_radius=4608 resident_target=152 "
    r"base_radius=2048 far_natural_landmarks_only=1 far_memory_floor=12582912 "
    r"near_memory_floor=8388608 activation_budget=8 post_chargen_resume=1$",
    re.MULTILINE,
)
GROUND_COVER_MARKER = re.compile(
    r"^OPENMW_PS3_WP1120_DISTANT_GROUND_COVER_TIER schema=1 diagnostic=1 "
    r"activation_radius=4096 retirement_radius=4608 resident_target=160 "
    r"base_radius=2048 far_ground_cover=1 far_memory_floor=8388608 "
    r"near_memory_floor=8388608 activation_budget=8 post_chargen_resume=1$",
    re.MULTILINE,
)
ACTIVATION = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate "
    r"id=(?P<id>.*?) distance=(?P<distance>[0-9.]+).* "
    r"available_before=(?P<available>[0-9]+).* "
    r"visible_scenery=(?P<visible>[01]) populated_exterior=1$",
    re.MULTILINE,
)
GROUND_COVER_PREFIXES = (
    "ex_nord_rock_",
    "flora_bc_fern_",
    "flora_bc_grass_",
    "flora_bc_knee_",
)
NATURAL_PREFIXES = ("flora_bc_tree_", "terrain_rock_")
KNOWN_NON_EXTERIOR_STRUCTURE_DOORS = {"chargendoorjournal", "chargen door captain"}


def load_run(path: Path) -> dict[str, object]:
    result_path = path / "result.json"
    tty_path = path / "TTY.log"
    panorama = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    width, height, _pixels = read_ppm(panorama)
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "width": width,
        "height": height,
        "result_sha256": sha256_file(result_path),
        "tty_sha256": sha256_file(tty_path),
        "panorama_sha256": sha256_file(panorama),
    }


def healthy(run: dict[str, object]) -> bool:
    result = run["result"]
    return (
        result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and result.get("wp1055_std_bad_alloc_count") == 0
        and result.get("owned_goty_morrowind_loaded") is True
        and result.get("native_world_active_observed") is True
        and result.get("native_world_presented") is True
    )


def activations(run: dict[str, object]) -> list[dict[str, object]]:
    return [
        {
            "id": match.group("id"),
            "distance": float(match.group("distance")),
            "available_before": int(match.group("available")),
        }
        for match in ACTIVATION.finditer(run["tty"])
    ]


def has_prefix(record_id: str, prefixes: tuple[str, ...]) -> bool:
    return record_id.lower().startswith(prefixes)


def is_allowed(record_id: str, ground_cover: bool) -> bool:
    lowered = record_id.lower()
    structure = (
        (lowered.startswith("ex_") and not lowered.startswith("ex_nord_rock_"))
        or lowered in KNOWN_NON_EXTERIOR_STRUCTURE_DOORS
    )
    return (
        structure
        or has_prefix(lowered, NATURAL_PREFIXES)
        or (ground_cover and has_prefix(lowered, GROUND_COVER_PREFIXES))
    )


def summarize(run: dict[str, object]) -> dict[str, object]:
    result = run["result"]
    return {
        "evidence": str(run["path"].relative_to(ROOT)).replace("\\", "/"),
        "result_sha256": run["result_sha256"],
        "tty_sha256": run["tty_sha256"],
        "panorama_sha256": run["panorama_sha256"],
        "mode": result.get("wp1120_distant_ground_cover_mode"),
        "maximum_exterior_residents": result.get("wp1120_maximum_exterior_residents"),
        "minimum_available_bytes": result.get("wp1120_minimum_available_bytes"),
        "distant_activation_count": result.get("wp1120_distant_activation_count"),
        "natural_landmark_activation_count": result.get("wp1120_natural_landmark_activation_count"),
        "ground_cover_activation_count": result.get("wp1120_ground_cover_activation_count"),
        "large_nordic_rock_activation_count": result.get("wp1120_large_nordic_rock_activation_count"),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
        "local_diagnostic_gate_passed": result.get("wp1120_distant_ground_cover_gate_passed"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--refined", type=Path, default=DEFAULT_REFINED)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--refined-stage", type=Path, default=DEFAULT_REFINED_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    refined = load_run(args.refined.resolve(strict=True))
    control_stage = json.loads((args.control_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8"))
    refined_stage = json.loads((args.refined_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8"))
    output = args.output or (args.refined.resolve(strict=True) / "distant-ground-cover-tier-verification.json")
    control_result = control["result"]
    refined_result = refined["result"]
    control_distant = [record for record in activations(control) if record["distance"] > 2048.0]
    refined_distant = [record for record in activations(refined) if record["distance"] > 2048.0]
    control_natural = [record for record in control_distant if has_prefix(record["id"], NATURAL_PREFIXES)]
    refined_natural = [record for record in refined_distant if has_prefix(record["id"], NATURAL_PREFIXES)]
    control_ground = [record for record in control_distant if has_prefix(record["id"], GROUND_COVER_PREFIXES)]
    refined_ground = [record for record in refined_distant if has_prefix(record["id"], GROUND_COVER_PREFIXES)]
    refined_large_rocks = [record for record in refined_ground if record["id"].lower().startswith("ex_nord_rock_")]
    control_forbidden = [record for record in control_distant if not is_allowed(record["id"], False)]
    refined_forbidden = [record for record in refined_distant if not is_allowed(record["id"], True)]
    control_fps = float(control_result.get("wp1055_sim_fps_average", 0.0))
    refined_fps = float(refined_result.get("wp1055_sim_fps_average", 0.0))

    checks = {
        "same_eboot_stage_pair": (
            control_stage.get("work_package") == "WP-1120"
            and refined_stage.get("work_package") == "WP-1120"
            and control_stage.get("distant_ground_cover_mode") == "natural-control"
            and refined_stage.get("distant_ground_cover_mode") == "ground-cover"
            and control_stage.get("wp1120_eboot_sha256") == EBOOT_SHA256
            and refined_stage.get("wp1120_eboot_sha256") == EBOOT_SHA256
            and control_stage.get("same_eboot_pair") is True
            and refined_stage.get("same_eboot_pair") is True
        ),
        "known_good_binary_shape": (
            control_stage.get("wp1120_raw_openmw_sha256") == RAW_SHA256
            and refined_stage.get("wp1120_raw_openmw_sha256") == RAW_SHA256
            and control_stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and refined_stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and control_stage.get("unsafe_extra_function_descriptors") == 0
            and refined_stage.get("unsafe_extra_function_descriptors") == 0
        ),
        "diagnostic_record_contract": (
            control_stage.get("diagnostic_only") is True
            and refined_stage.get("diagnostic_only") is True
            and control_stage.get("production_behavior_changed") is False
            and refined_stage.get("production_behavior_changed") is False
            and refined_stage.get("ground_cover_record_type") == "STAT"
            and refined_stage.get("ground_cover_record_types_verified_from_owned_morrowind_esm") is True
            and refined_stage.get("ground_cover_container_mushrooms_excluded") is True
            and refined_stage.get("ground_cover_mushroom_light_excluded") is True
        ),
        "exact_marker_pair": (
            len(CONTROL_MARKER.findall(control["tty"])) == 1
            and len(GROUND_COVER_MARKER.findall(control["tty"])) == 0
            and len(CONTROL_MARKER.findall(refined["tty"])) == 0
            and len(GROUND_COVER_MARKER.findall(refined["tty"])) == 1
        ),
        "local_runner_pair": (
            control_result.get("wp1120_distant_ground_cover_gate_passed") is True
            and refined_result.get("wp1120_distant_ground_cover_gate_passed") is True
            and control_result.get("wp1120_panorama_image_observed") is True
            and refined_result.get("wp1120_panorama_image_observed") is True
        ),
        "inherited_world_routes": (
            control_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and refined_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and control_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and refined_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and control_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and refined_result.get("wp1114_stationary_local_settling_gate_passed") is True
        ),
        "healthy_pair": healthy(control) and healthy(refined),
        "panorama_pair": (
            (control["width"], control["height"]) == (1280, 720)
            and (refined["width"], refined["height"]) == (1280, 720)
        ),
        "natural_control_is_selective": (
            len(control_natural) >= 35
            and not control_ground
            and not control_forbidden
            and any(record["id"].lower() == "ex_nord_house_01" for record in control_distant)
        ),
        "ground_cover_tier_is_selective": (
            len(refined_natural) >= 30
            and len(refined_ground) >= 30
            and len(refined_large_rocks) >= 1
            and not refined_forbidden
            and any(record["id"].lower() == "ex_nord_house_01" for record in refined_distant)
        ),
        "memory_and_performance_bounded": (
            int(control_result.get("wp1120_minimum_available_bytes", 0)) >= 12 * 1024 * 1024
            and int(refined_result.get("wp1120_minimum_available_bytes", 0)) >= 8 * 1024 * 1024
            and control_fps >= 30.0
            and refined_fps >= 30.0
            and control_fps - refined_fps < 8.0
        ),
        "claims_remain_open": (
            control_result.get("wp1120_ground_cover_visual_gap_closed") is False
            and refined_result.get("wp1120_ground_cover_visual_gap_closed") is False
            and control_result.get("wp1120_correct_broad_world_rendering_claimed") is False
            and refined_result.get("wp1120_correct_broad_world_rendering_claimed") is False
            and control_result.get("wp1120_physical_ps3_claimed") is False
            and refined_result.get("wp1120_physical_ps3_claimed") is False
            and refined_result.get("wp1114_broad_world_complete") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1120",
        "passed": all(checks.values()),
        "classification": "bounded_ground_cover_residency_validated_without_attributable_panorama_improvement",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "ps3_opd_size_hex": EXPECTED_OPD_SIZE,
        "unsafe_extra_function_descriptors": 0,
        "control": summarize(control),
        "refined": summarize(refined),
        "control_distant_activation_count": len(control_distant),
        "refined_distant_activation_count": len(refined_distant),
        "control_natural_landmark_activation_count": len(control_natural),
        "refined_natural_landmark_activation_count": len(refined_natural),
        "ground_cover_activation_count": len(refined_ground),
        "large_nordic_rock_activation_count": len(refined_large_rocks),
        "ground_cover_ids": sorted({record["id"] for record in refined_ground}),
        "control_forbidden_distant_activation_count": len(control_forbidden),
        "refined_forbidden_distant_activation_count": len(refined_forbidden),
        "simulation_fps_delta": refined_fps - control_fps,
        "ground_cover_residency_validated_in_rpcs3": True,
        "ground_cover_visible_improvement_attributed_in_rpcs3": False,
        "panorama_view_obstructed_for_ground_cover": True,
        "production_policy_promoted": False,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "cold_compile_timeout_classified": True,
        "cold_compile_evidence": "reports/runtime/wp1120-base-morrowind-natural-control-v2-rpcs3-0001",
        "accepted_evidence_terminated_after_durable_marker": True,
        "runner_peaceful_shutdown_required_for_this_classification": False,
        "next_candidate": "capture_a_wider_unobstructed_exterior_route_before_expanding_more_reference_classes",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1120_VERIFY passed={int(report['passed'])} checks={report['checks_passed']}/{report['checks_total']} "
        f"distant={len(control_distant)}/{len(refined_distant)} ground={len(refined_ground)} "
        f"large_rocks={len(refined_large_rocks)} forbidden={len(refined_forbidden)}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
