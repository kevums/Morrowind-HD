#!/usr/bin/env python3
"""Verify WP1127 camera-visible far residency against the WP1125 panorama."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

try:
    from verify_owned_base_morrowind_near_mixed_detail_priority_wp1125 import (
        activation_summary,
        camera_summary,
        healthy,
        image_difference,
        load_run,
    )
except ModuleNotFoundError:
    from tools.verify_owned_base_morrowind_near_mixed_detail_priority_wp1125 import (
        activation_summary,
        camera_summary,
        healthy,
        image_difference,
        load_run,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1125-base-morrowind-near-mixed-detail-priority-v1-rpcs3-0002"
DEFAULT_CANDIDATE = ROOT / "reports/runtime/wp1127-base-morrowind-camera-visible-far-rebalance-v1-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1127-owned-base-morrowind-camera-visible-far-rebalance-rpcs3-v1"
DEFAULT_CONTROL_AUDIT = ROOT / "reports/renderer/wp1126-final-residency-audit.json"
DEFAULT_CANDIDATE_AUDIT = ROOT / "reports/renderer/wp1127-camera-visible-far-residency-audit.json"
CONTROL_EBOOT_SHA256 = "3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3"
RAW_SHA256 = "4acc16fa35ace68c7ffab6bbf0a96027dea0ce861e2c2fe587a1930b980e6204"
LINKED_SHA256 = "a61127574632b8385e93b849df61009155509ac15d6be6f1a7fc64ba15bdecdd"
EBOOT_SHA256 = "8e114a6e3f22a663fcc6b4d69fdfdd8abfdf8267ed077689f6fdb278c3d185ef"
PANORAMA_SHA256 = "03a50996620dc5ebb6010f0213adeb410256fd0c019a2f559fc5e1aaf800aa2c"
REBALANCE = re.compile(
    r"^OPENMW_PS3_WP1127_CAMERA_VISIBLE_FAR_REBALANCE "
    r"schema=1 release_default=1 view_half_angle=0\.75 "
    r"retention_half_angle=1\.0 camera_yaw=(?P<yaw>-?[0-9.]+) "
    r"retired=(?P<retired>[0-9]+) near_radius=2048 far_radius=4096 "
    r"activation_budget=8 memory_floor=8388608$",
    re.MULTILINE,
)
RETIREMENT = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=retire "
    r"id=.*? distance=(?P<distance>[0-9.]+) ",
    re.MULTILINE,
)
READY_TEXT = "OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY"


def pale_band_pixels(run: dict[str, object]) -> int:
    width = int(run["width"])
    pixels = run["pixels"]
    count = 0
    for y in range(300, 425):
        for x in range(width):
            offset = (y * width + x) * 3
            red, green, blue = pixels[offset : offset + 3]
            count += red > 220 and green > 210 and blue > 195
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--control-audit", type=Path, default=DEFAULT_CONTROL_AUDIT)
    parser.add_argument("--candidate-audit", type=Path, default=DEFAULT_CANDIDATE_AUDIT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    candidate = load_run(args.candidate.resolve(strict=True))
    stage = json.loads((args.stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8"))
    control_audit = json.loads(args.control_audit.resolve(strict=True).read_text(encoding="utf-8"))
    candidate_audit = json.loads(args.candidate_audit.resolve(strict=True).read_text(encoding="utf-8"))
    control_camera = camera_summary(str(control["tty"]))
    candidate_camera = camera_summary(str(candidate["tty"]))
    control_activation = activation_summary(str(control["tty"]))
    candidate_activation = activation_summary(str(candidate["tty"]))
    difference = image_difference(control, candidate)
    control_pale = pale_band_pixels(control)
    candidate_pale = pale_band_pixels(candidate)
    result = candidate["result"]
    tty_to_capture = str(candidate["tty"]).split(READY_TEXT, 1)[0]
    rebalances = list(REBALANCE.finditer(tty_to_capture))
    retirements = [float(match.group("distance")) for match in RETIREMENT.finditer(tty_to_capture)]
    retired_total = sum(int(match.group("retired")) for match in rebalances)
    control_exact = control_audit["exact_instance_reconstruction"]
    candidate_exact = candidate_audit["exact_instance_reconstruction"]
    control_far = control_audit["far_visible_audit"]
    candidate_far = candidate_audit["far_visible_audit"]
    control_capture = control_audit["capture_residency_update"]
    candidate_capture = candidate_audit["capture_residency_update"]
    candidate_terminal = candidate_audit["terminal_residency_update"]

    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1127"
            and stage.get("source_stage_work_package") == "WP-1125"
            and stage.get("camera_visible_far_priority_release_default") is True
            and stage.get("camera_view_rebalance_enabled") is True
            and stage.get("camera_view_half_angle_radians") == 0.75
            and stage.get("camera_retention_half_angle_radians") == 1.0
            and stage.get("camera_view_hysteresis_radians") == 0.25
            and stage.get("production_behavior_changed") is True
            and stage.get("diagnostic_only") is False
        ),
        "known_good_binary_shape": (
            stage.get("wp1127_raw_openmw_sha256") == RAW_SHA256
            and stage.get("wp1127_linked_elf_sha256") == LINKED_SHA256
            and stage.get("wp1127_eboot_sha256") == EBOOT_SHA256
            and stage.get("ps3_opd_size_hex") == "0x2805c0"
            and stage.get("unsafe_extra_function_descriptors") == 0
        ),
        "only_eboot_changed": (
            stage.get("control_wp1125_eboot_sha256") == CONTROL_EBOOT_SHA256
            and stage.get("only_payload_changes_from_wp1125") == ["USRDIR/EBOOT.BIN"]
        ),
        "camera_rebalance_marker_exact": (
            len(rebalances) == 20 and retired_total == 131
        ),
        "camera_rebalance_never_retires_near": (
            len(retirements) == retired_total
            and min(retirements, default=0.0) > 2048.0
        ),
        "control_capture_reconstruction_exact": (
            control_audit["resident_reconstruction_exact"] is True
            and control_audit["logged_capture_resident_count"] == 168
            and control_exact["active_reference_count"] == 168
            and control_exact["match_failure_count"] == 0
        ),
        "candidate_capture_reconstruction_exact": (
            candidate_audit["resident_reconstruction_exact"] is True
            and candidate_audit["logged_capture_resident_count"] == 189
            and candidate_exact["active_reference_count"] == 189
            and candidate_exact["match_failure_count"] == 0
            and candidate_exact["maximum_match_error"] < 0.01
        ),
        "near_capture_coverage_complete": (
            control_exact["exact_near_reference_count"] == 121
            and control_exact["exact_missing_near_reference_count"] == 2
            and candidate_exact["exact_near_reference_count"] == 121
            and candidate_exact["exact_missing_near_reference_count"] == 0
        ),
        "camera_visible_far_coverage_complete": (
            control_far["in_view_reference_count"] == 39
            and control_far["in_view_resident_reference_count"] == 24
            and control_far["in_view_missing_reference_count"] == 15
            and candidate_far["in_view_reference_count"] == 39
            and candidate_far["in_view_resident_reference_count"] == 39
            and candidate_far["in_view_missing_reference_count"] == 0
        ),
        "successful_activation_floor_preserved": (
            candidate_activation["minimum_available_before_activation_bytes"]
            >= 8 * 1024 * 1024
            and stage.get("activation_memory_floor_lowered") is False
        ),
        "capture_not_memory_blocked": (
            control_capture["memory_blocked"] is False
            and candidate_capture["memory_blocked"] is False
            and candidate_capture["before_activation_available_bytes"] >= 8 * 1024 * 1024
        ),
        "later_memory_floor_preserved": (
            candidate_terminal["memory_blocked"] is True
            and candidate_terminal["before_activation_available_bytes"] < 8 * 1024 * 1024
            and candidate_terminal["activation_memory_floor_bytes"] == 8 * 1024 * 1024
        ),
        "same_marsh_camera": (
            control_camera["ready_marker_count"] == 1
            and candidate_camera["ready_marker_count"] == 1
            and abs(float(control_camera["x"]) - float(candidate_camera["x"])) < 4.0
            and abs(float(control_camera["y"]) - float(candidate_camera["y"])) < 4.0
            and abs(float(control_camera["yaw"]) - float(candidate_camera["yaw"])) < 0.01
        ),
        "healthy_native_world": healthy(candidate),
        "performance_target_met_in_rpcs3": float(result.get("wp1055_sim_fps_average", 0.0)) >= 30.0,
        "panorama_captured": (
            (candidate["width"], candidate["height"]) == (1280, 720)
            and candidate["panorama_sha256"] == PANORAMA_SHA256
        ),
        "capture_changes_with_complete_residency": (
            difference["differing_pixels"] >= 400_000
            and difference["lower_half_differing_pixels"] >= 380_000
        ),
        "pale_band_remains_open": (
            abs(candidate_pale - control_pale) <= 1000
            and candidate_pale >= 100_000
        ),
        "open_ended_runner_lifecycle_classified": (
            result.get("timed_out") is True
            and result.get("native_world_active_observed") is True
            and result.get("wp1055_complete_count") == 1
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
        "work_package": "WP-1127",
        "passed": all(checks.values()),
        "classification": "camera_visible_residency_complete_but_pale_band_persists",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "control": {
            "evidence": str(control["path"].relative_to(ROOT)).replace("\\", "/"),
            "capture_residents": control_audit["logged_capture_resident_count"],
            "missing_near": control_exact["exact_missing_near_reference_count"],
            "in_view_far_residents": control_far["in_view_resident_reference_count"],
            "in_view_far_missing": control_far["in_view_missing_reference_count"],
            "pale_band_pixels": control_pale,
            "camera": control_camera,
            "panorama_sha256": control["panorama_sha256"],
        },
        "candidate": {
            "evidence": str(candidate["path"].relative_to(ROOT)).replace("\\", "/"),
            "capture_residents": candidate_audit["logged_capture_resident_count"],
            "missing_near": candidate_exact["exact_missing_near_reference_count"],
            "in_view_far_residents": candidate_far["in_view_resident_reference_count"],
            "in_view_far_missing": candidate_far["in_view_missing_reference_count"],
            "resident_outside_retention": candidate_far["resident_outside_retention_count"],
            "capture_available_bytes": candidate_capture["before_activation_available_bytes"],
            "minimum_successful_activation_available_bytes": candidate_activation[
                "minimum_available_before_activation_bytes"
            ],
            "rebalance_count": len(rebalances),
            "rebalance_retired_total": retired_total,
            "minimum_rebalanced_retirement_distance": min(retirements, default=None),
            "simulation_fps_average": float(result.get("wp1055_sim_fps_average", 0.0)),
            "pale_band_pixels": candidate_pale,
            "camera": candidate_camera,
            "result_sha256": candidate["result_sha256"],
            "tty_sha256": candidate["tty_sha256"],
            "panorama_sha256": candidate["panorama_sha256"],
        },
        "image_difference": difference,
        "eboot_sha256": EBOOT_SHA256,
        "linked_elf_sha256": LINKED_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "ps3_opd_size_hex": "0x2805c0",
        "production_policy_promoted": True,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "runner_peaceful_shutdown_required_for_this_classification": False,
        "next_candidate": "trace_flora_bc_tree_02_from_scene_residency_through_native_rsx_geometry_submission",
    }
    output = args.output or (ROOT / "reports/renderer/wp1127-camera-visible-far-rebalance.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1127_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"capture={control_audit['logged_capture_resident_count']}->"
        f"{candidate_audit['logged_capture_resident_count']} "
        f"far_missing={control_far['in_view_missing_reference_count']}->"
        f"{candidate_far['in_view_missing_reference_count']} "
        f"pale={control_pale}->{candidate_pale}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
