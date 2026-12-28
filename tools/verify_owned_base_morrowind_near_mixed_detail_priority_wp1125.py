#!/usr/bin/env python3
"""Verify the WP1125 near-first residency repair against the WP1121 marsh baseline."""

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
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001"
DEFAULT_REFINED = ROOT / "reports/runtime/wp1125-base-morrowind-near-mixed-detail-priority-v1-rpcs3-0002"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1125-owned-base-morrowind-near-mixed-detail-priority-rpcs3-v1"
CONTROL_EBOOT_SHA256 = "7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325"
EBOOT_SHA256 = "3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3"
LINKED_SHA256 = "2f768b04e9cec08eebe1e9500c19321fed1b0af20d12e972d18fd2023fa1e5a6"
RAW_SHA256 = "1596e7f58b0cf02f5ed90a3a5fd36a1c2f2da0957c07841a129f4f7d6687b4f1"
EXPECTED_OPD_SIZE = "0x280578"
PRIORITY_MARKER = re.compile(
    r"^OPENMW_PS3_WP1125_NEAR_MIXED_DETAIL_PRIORITY schema=1 release_default=1 "
    r"near_radius=2048 near_first=1 far_visible_second=1 resident_target=160 "
    r"activation_budget=8 memory_floor=8388608 terrain_radius=1$",
    re.MULTILINE,
)
VIEW_MARKER = re.compile(
    r"^OPENMW_PS3_WP1121_WIDE_EXTERIOR_VIEW schema=1 mode=marsh "
    r"target_x=-10050\.0 target_y=-75850\.0 same_route=1 same_residency=1 "
    r"ordinary_controller_yaw=1 direct_camera_write=0$",
    re.MULTILINE,
)
READY_MARKER = re.compile(
    r"^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY schema=1 marker_written=1 "
    r"x=(?P<x>-?[0-9]+\.[0-9]+) y=(?P<y>-?[0-9]+\.[0-9]+) "
    r"z=(?P<z>-?[0-9]+\.[0-9]+) yaw=(?P<yaw>-?[0-9]+\.[0-9]+) "
    r"pitch=(?P<pitch>-?[0-9]+\.[0-9]+) target_x=-10050\.0 target_y=-75850\.0$",
    re.MULTILINE,
)
ACTIVATION = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate "
    r"id=(?P<id>.*?) distance=(?P<distance>[0-9.]+) "
    r"player_x=(?P<x>-?[0-9.]+) player_y=(?P<y>-?[0-9.]+) "
    r"available_before=(?P<available>[0-9]+) visible_scenery=(?P<visible>[01]) "
    r"populated_exterior=[01]$",
    re.MULTILINE,
)


def load_run(path: Path) -> dict[str, object]:
    result_path = path / "result.json"
    tty_path = path / "TTY.log"
    panorama_path = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    width, height, pixels = read_ppm(panorama_path)
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "width": width,
        "height": height,
        "pixels": pixels,
        "result_sha256": sha256_file(result_path),
        "tty_sha256": sha256_file(tty_path),
        "panorama_sha256": sha256_file(panorama_path),
    }


def activation_summary(tty: str) -> dict[str, object]:
    matches = list(ACTIVATION.finditer(tty))
    near = [match for match in matches if float(match.group("distance")) <= 2048.0]
    far = [match for match in matches if float(match.group("distance")) > 2048.0]
    nonvisible_near = [match for match in near if match.group("visible") == "0"]
    expected = [match for match in near if match.group("id").lower() == "flora_bc_fern_01"]
    near_after_far_global = 0
    near_after_far_within_position = 0
    seen_far_global = False
    current_position: tuple[str, str] | None = None
    seen_far_at_position = False
    first_far_index: int | None = None
    for index, match in enumerate(matches):
        position = (match.group("x"), match.group("y"))
        if position != current_position:
            current_position = position
            seen_far_at_position = False
        if float(match.group("distance")) > 2048.0:
            if first_far_index is None:
                first_far_index = index
            seen_far_global = True
            seen_far_at_position = True
        elif seen_far_global:
            near_after_far_global += 1
            if seen_far_at_position:
                near_after_far_within_position += 1
    available = [int(match.group("available")) for match in matches]
    return {
        "activation_count": len(matches),
        "near_activation_count": len(near),
        "far_activation_count": len(far),
        "nonvisible_near_activation_count": len(nonvisible_near),
        "flora_bc_fern_01_activation_count": len(expected),
        "first_far_activation_index": first_far_index,
        "near_after_far_global_count": near_after_far_global,
        "near_after_far_within_position_count": near_after_far_within_position,
        "minimum_available_before_activation_bytes": min(available) if available else 0,
    }


def camera_summary(tty: str) -> dict[str, object]:
    view = list(VIEW_MARKER.finditer(tty))
    ready = list(READY_MARKER.finditer(tty))
    return {
        "view_marker_count": len(view),
        "ready_marker_count": len(ready),
        "x": float(ready[0].group("x")) if len(ready) == 1 else None,
        "y": float(ready[0].group("y")) if len(ready) == 1 else None,
        "z": float(ready[0].group("z")) if len(ready) == 1 else None,
        "yaw": float(ready[0].group("yaw")) if len(ready) == 1 else None,
        "pitch": float(ready[0].group("pitch")) if len(ready) == 1 else None,
    }


def image_difference(control: dict[str, object], refined: dict[str, object]) -> dict[str, object]:
    width = int(control["width"])
    height = int(control["height"])
    control_pixels = list(zip(control["pixels"][0::3], control["pixels"][1::3], control["pixels"][2::3]))
    refined_pixels = list(zip(refined["pixels"][0::3], refined["pixels"][1::3], refined["pixels"][2::3]))
    different = 0
    lower_half_different = 0
    dark_added = 0
    lower_half_dark_added = 0
    for index, (before, after) in enumerate(zip(control_pixels, refined_pixels)):
        row = index // width
        if before != after:
            different += 1
            if row >= height // 2:
                lower_half_different += 1
        if sum(after) < 300 <= sum(before):
            dark_added += 1
            if row >= height // 2:
                lower_half_dark_added += 1
    return {
        "differing_pixels": different,
        "lower_half_differing_pixels": lower_half_different,
        "dark_world_pixels_added": dark_added,
        "lower_half_dark_world_pixels_added": lower_half_dark_added,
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
        and result.get("native_world_readback_independent_passed") is True
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--refined", type=Path, default=DEFAULT_REFINED)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    refined = load_run(args.refined.resolve(strict=True))
    stage = json.loads((args.stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8"))
    control_activation = activation_summary(str(control["tty"]))
    refined_activation = activation_summary(str(refined["tty"]))
    control_camera = camera_summary(str(control["tty"]))
    refined_camera = camera_summary(str(refined["tty"]))
    difference = image_difference(control, refined)
    result = refined["result"]
    fps = float(result.get("wp1055_sim_fps_average", 0.0))

    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1125"
            and stage.get("source_stage_work_package") == "WP-1121"
            and stage.get("near_mixed_detail_priority_release_default") is True
            and stage.get("near_mixed_detail_first") is True
            and stage.get("far_visible_scenery_second") is True
            and stage.get("candidate_distance_order_within_tier") is True
            and stage.get("production_behavior_changed") is True
            and stage.get("diagnostic_only") is False
        ),
        "known_good_binary_shape": (
            stage.get("wp1125_eboot_sha256") == EBOOT_SHA256
            and stage.get("wp1125_linked_elf_sha256") == LINKED_SHA256
            and stage.get("wp1125_raw_openmw_sha256") == RAW_SHA256
            and stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and stage.get("unsafe_extra_function_descriptors") == 0
        ),
        "only_eboot_changed": (
            stage.get("control_wp1121_eboot_sha256") == CONTROL_EBOOT_SHA256
            and stage.get("only_payload_changes_from_wp1121_marsh_source") == ["USRDIR/EBOOT.BIN"]
        ),
        "priority_marker_exact": len(PRIORITY_MARKER.findall(str(refined["tty"]))) == 1,
        "local_runtime_gate": (
            result.get("wp1061_stage_matched") is True
            and result.get("wp1125_near_mixed_detail_priority_gate_passed") is True
            and result.get("wp1125_panorama_image_observed") is True
        ),
        "healthy_native_world": healthy(refined),
        "near_mixed_detail_admitted": (
            control_activation["nonvisible_near_activation_count"] == 0
            and refined_activation["nonvisible_near_activation_count"] >= 50
            and refined_activation["near_activation_count"] > control_activation["near_activation_count"]
        ),
        "expected_harvestable_fern_admitted": (
            control_activation["flora_bc_fern_01_activation_count"] == 0
            and refined_activation["flora_bc_fern_01_activation_count"] >= 1
        ),
        "near_first_within_each_update": (
            refined_activation["near_after_far_within_position_count"] == 0
            and result.get("wp1125_near_after_far_within_position_count") == 0
        ),
        "far_visible_second_preserved": (
            refined_activation["far_activation_count"] > 0
            and refined_activation["far_activation_count"] < control_activation["far_activation_count"]
        ),
        "memory_and_residency_bounded": (
            refined_activation["minimum_available_before_activation_bytes"] >= 8 * 1024 * 1024
            and int(result.get("wp1125_maximum_exterior_residents", 0)) >= 160
        ),
        "same_marsh_camera": (
            control_camera["view_marker_count"] == 1
            and refined_camera["view_marker_count"] == 1
            and control_camera["ready_marker_count"] == 1
            and refined_camera["ready_marker_count"] == 1
            and abs(float(control_camera["x"]) - float(refined_camera["x"])) < 4.0
            and abs(float(control_camera["y"]) - float(refined_camera["y"])) < 4.0
            and abs(float(control_camera["yaw"]) - float(refined_camera["yaw"])) < 0.01
        ),
        "panorama_dimensions_preserved": (
            (control["width"], control["height"]) == (1280, 720)
            and (refined["width"], refined["height"]) == (1280, 720)
        ),
        "foreground_geometry_changed": (
            difference["differing_pixels"] >= 10_000
            and difference["lower_half_differing_pixels"] >= 5_000
            and difference["lower_half_dark_world_pixels_added"] >= 1_000
        ),
        "performance_target_met_in_rpcs3": fps >= 30.0,
        "open_ended_runner_lifecycle_classified": (
            result.get("timed_out") is True
            and result.get("native_world_active_observed") is True
            and result.get("wp1125_near_mixed_detail_priority_gate_passed") is True
            and result.get("peaceful_shutdown_observed") is False
        ),
        "claims_remain_open": (
            stage.get("broad_world_complete") is False
            and stage.get("single_player_start_to_visible_world_gate_complete") is False
            and stage.get("tes3mp_start_to_visible_world_gate_complete") is False
            and stage.get("physical_ps3_evidence") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1125",
        "passed": all(checks.values()),
        "classification": "near_first_residency_repairs_starvation_and_adds_near_environment_geometry",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "control": {
            "evidence": str(control["path"].relative_to(ROOT)).replace("\\", "/"),
            "result_sha256": control["result_sha256"],
            "tty_sha256": control["tty_sha256"],
            "panorama_sha256": control["panorama_sha256"],
            "activation": control_activation,
            "camera": control_camera,
        },
        "refined": {
            "evidence": str(refined["path"].relative_to(ROOT)).replace("\\", "/"),
            "result_sha256": refined["result_sha256"],
            "tty_sha256": refined["tty_sha256"],
            "panorama_sha256": refined["panorama_sha256"],
            "activation": refined_activation,
            "camera": refined_camera,
            "maximum_exterior_residents": result.get("wp1125_maximum_exterior_residents"),
            "simulation_fps_average": fps,
        },
        "image_difference": difference,
        "eboot_sha256": EBOOT_SHA256,
        "linked_elf_sha256": LINKED_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "ps3_opd_size_hex": EXPECTED_OPD_SIZE,
        "production_policy_promoted": True,
        "near_mixed_detail_starvation_repaired_in_rpcs3": True,
        "pale_fog_horizon_expected_to_remain": True,
        "complete_cloud_sky": False,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "accepted_evidence_terminated_after_durable_marker": True,
        "runner_peaceful_shutdown_required_for_this_classification": False,
        "next_candidate": "classify_the_next_missing_near_or_mid_distance_reference_submission_after_near_first_residency",
    }
    output = args.output or (refined["path"] / "near-mixed-detail-priority-verification.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1125_VERIFY passed={int(report['passed'])} checks={report['checks_passed']}/{report['checks_total']} "
        f"near={control_activation['near_activation_count']}->{refined_activation['near_activation_count']} "
        f"nonvisible={control_activation['nonvisible_near_activation_count']}->"
        f"{refined_activation['nonvisible_near_activation_count']} diff={difference['differing_pixels']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
