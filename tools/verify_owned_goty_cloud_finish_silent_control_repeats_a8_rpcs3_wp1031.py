#!/usr/bin/env python3
"""Verify WP1031 repeated exact WP1030 silent A8 controls."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import verify_owned_goty_cloud_finish_silent_a8_rpcs3_wp1030 as wp1030
import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common
import verify_owned_goty_main_display_a8_rpcs3_wp1025 as bounds_common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "135225644eafda4f99720968759378d49d14a44fd7128b1e5d9e7c20edb1888b"
EXPECTED_STAGE_RESULT_SHA256 = "0d8d53524318a782ac929bebe08c84539b8738157c00cc32ae01dfa08113c766"
EXPECTED_A8_MARKER_SHA256 = "674062c2ddc195a7351a98d902bf3560097e184e63a525ed56577ff8aeedd57e"
EXPECTED_FRAME_SHA256 = [
    "4cf2501dd8d5af99253fe879422fe779d51b504d9de781277d93197832a6fceb",
    "c2c35c1a92c71ba958793ba5c821886470dd3a40494668abe3eb3c7127087043",
    "8d8c5b8377f9c32c6f26bbcc4fa323978e2bd5b3ff25b217a4fc14446db5d72c",
    "27a4a78d4f973b28b56316c65632a44d2fdf482b02b1a57e6d65f622879219c0",
]
EXPECTED_RESULT_SHA256 = [
    "a536d282784e04cb054257c9893c6a0ce45306221e298969e9f7566efa3dc8d9",
    "9e097e1e7fa1c2dc1d1f2eae89a789da73742338e0eccbbbf51c7ac461b4a1d3",
    "5b399d610f23e4820441527dbee67b3772df8cba47ceaf2e17d6e134af86395e",
    "4b66d4d9ab507175f2e9503f04095246632fffd05cdd8804b174add44195ea78",
]
EXPECTED_TTY_SHA256 = [
    "b08f3098ca72242f54ee5609996adcd9654496b3c31212858b6ec87e233fd20b",
    "632c2c573e42dff05f91c02417d4d695af6dc50bfe4b8fb64e0a44eb18a8b8e8",
    "72a60d04cced608af3ba968bc57e860ba371af71555822e82c2bbd65d5f8252d",
    "4cf3e1127ae17aaf28761c405ac2e6305670ddea0f074f1a22a3c5ae2d230247",
]
DEFAULT_EVIDENCE_DIRS = [
    ROOT / "reports/runtime/wp1030-cloud-finish-silent-control-a8-rpcs3-0001",
    ROOT / "reports/runtime/wp1031-cloud-finish-silent-control-a8-rpcs3-0001",
    ROOT / "reports/runtime/wp1031-cloud-finish-silent-control-a8-rpcs3-0002",
    ROOT / "reports/runtime/wp1031-cloud-finish-silent-control-a8-rpcs3-0003",
]
DEFAULT_STAGE_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1030-owned-goty-cloud-finish-silent-control-a8-rpcs3-v1/result.json"
)
WP1025_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/main-display-a8-verification.json"
)
WP1028_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001/cloud-finish-disabled-a8-verification.json"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def route_passed(result: dict[str, object]) -> bool:
    return (
        result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("passed") is True
        and result.get("wp961_gate_passed") is True
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 11
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
    )


def verify(evidence_dirs: list[Path], stage_result_path: Path) -> dict[str, object]:
    if len(evidence_dirs) != 4:
        raise ValueError("WP1031 requires exactly four exact-control observations")
    resolved = [path.resolve(strict=True) for path in evidence_dirs]
    stage_path = stage_result_path.resolve(strict=True)
    required_names = (
        "result.json",
        "TTY.log",
        "guest-door-transition-frame.ppm",
        "main-display-a8.txt",
        "sky-native-submission.txt",
        "cloud-contract.txt",
    )
    for directory in resolved:
        for name in required_names:
            path = directory / name
            if not path.is_file():
                raise FileNotFoundError(path)
    for path in (stage_path, WP1025_VERIFICATION, WP1028_VERIFICATION):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_path.read_text(encoding="utf-8-sig"))
    results = [
        json.loads((directory / "result.json").read_text(encoding="utf-8-sig"))
        for directory in resolved
    ]
    ttys = [
        (directory / "TTY.log").read_text(encoding="utf-8", errors="replace")
        for directory in resolved
    ]
    frames: list[dict[str, object]] = []
    for directory, result in zip(resolved, results, strict=True):
        frame_path = directory / "guest-door-transition-frame.ppm"
        width, height, pixels = common.read_ppm(frame_path)
        anomaly_sets = wp1030.anomalies(pixels)
        frames.append(
            {
                "evidence": str(directory),
                "elapsed_seconds": result.get("elapsed_seconds"),
                "width": width,
                "height": height,
                "high_chroma_pixels": len(anomaly_sets["high_chroma"]),
                "high_chroma_bounds": bounds_common.bounds(
                    anomaly_sets["high_chroma"], width
                ),
                "saturated_primary_pixels": len(anomaly_sets["saturated"]),
                "saturated_primary_bounds": bounds_common.bounds(
                    anomaly_sets["saturated"], width
                ),
                "frame_sha256": sha256_file(frame_path),
                "result_sha256": sha256_file(directory / "result.json"),
                "tty_sha256": sha256_file(directory / "TTY.log"),
            }
        )

    sentinels = set(stage.get("enabled_sentinels", []))
    wp1025 = json.loads(WP1025_VERIFICATION.read_text(encoding="utf-8"))
    wp1028 = json.loads(WP1028_VERIFICATION.read_text(encoding="utf-8"))
    sample_count = len(frames)
    failure_count = sum(frame["high_chroma_pixels"] > 0 for frame in frames)
    upper_bound = 1.0 - math.pow(0.05, 1.0 / sample_count)

    checks: dict[str, bool] = {}
    checks["exact_control_stage_is_hash_pinned"] = (
        sha256_file(stage_path) == EXPECTED_STAGE_RESULT_SHA256
        and stage.get("work_package") == "WP-1030"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("cloud_finish_silent_mode") == "control"
        and stage.get("cloud_finish_silent_finish") is False
        and stage.get("cloud_finish_silent_finish_count") == 0
    )
    checks["control_boundary_is_silent_and_release_disabled"] = (
        stage.get("cloud_finish_silent_stdout_record") is False
        and stage.get("cloud_finish_silent_marker_write") is False
        and stage.get("production_behavior_changed") is False
        and "wp1030-cloud-finish-silent-control.enabled" in sentinels
        and "wp1030-cloud-finish-silent-variant.enabled" not in sentinels
    )
    checks["all_four_routes_pass"] = all(route_passed(result) for result in results)
    checks["all_four_runs_have_no_fatal_or_enomem"] = all(
        result.get("fatal_lines") == 0 and result.get("cell_enomem_lines") == 0
        for result in results
    )
    checks["all_four_a8_markers_are_identical"] = all(
        sha256_file(directory / "main-display-a8.txt") == EXPECTED_A8_MARKER_SHA256
        for directory in resolved
    )
    checks["all_four_frames_are_valid"] = all(
        frame["width"] == 1280 and frame["height"] == 720 for frame in frames
    )
    checks["all_four_frames_are_signature_clean"] = all(
        frame["high_chroma_pixels"] == 0
        and frame["saturated_primary_pixels"] == 0
        for frame in frames
    )
    checks["captures_are_independent_and_hash_pinned"] = (
        [frame["frame_sha256"] for frame in frames] == EXPECTED_FRAME_SHA256
        and [frame["result_sha256"] for frame in frames] == EXPECTED_RESULT_SHA256
        and [frame["tty_sha256"] for frame in frames] == EXPECTED_TTY_SHA256
        and len(set(frame["frame_sha256"] for frame in frames)) == sample_count
    )
    checks["runtime_has_no_finish_boundary_io"] = all(
        "OPENMW_PS3_WP1030" not in tty
        and "OPENMW_PS3_WP1029_CLOUD_FINISH_MATCHED" not in tty
        and not (directory / "cloud-finish-silent.txt").exists()
        and not (directory / "cloud-finish-matched.txt").exists()
        for directory, tty in zip(resolved, ttys, strict=True)
    )
    checks["prior_failure_controls_remain_exact"] = (
        wp1025.get("corruption", {}).get("a8_high_chroma_pixels") == 22291
        and wp1028.get("corruption", {}).get("finish_disabled_high_chroma_pixels")
        == 290
    )
    checks["zero_failure_upper_bound_is_not_repair_certification"] = (
        failure_count == 0
        and math.isclose(upper_bound, 0.5271291954984121)
        and upper_bound > 0.5
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("physical_hardware_target") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1031",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "four_exact_wp1030_silent_controls_clean_positive_control_reproducibility_required",
        "stage_result": str(stage_path),
        "stage_result_sha256": sha256_file(stage_path),
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "sample_count": sample_count,
        "route_pass_count": sum(route_passed(result) for result in results),
        "failure_count": failure_count,
        "observed_failure_rate": failure_count / sample_count,
        "one_sided_95pct_zero_failure_upper_bound": upper_bound,
        "samples": frames,
        "prior_controls": {
            "wp1025_high_chroma_pixels": 22291,
            "wp1028_high_chroma_pixels": 290,
        },
        "finish_effect_observable": False,
        "finish_isolated_as_suppression_cause": False,
        "a8_production_repair_selected": False,
        "wp1028_positive_control_repetition_required": True,
        "next_test": "repeat_exact_wp1028_previously_failing_control",
        "production_behavior_changed": False,
        "production_repair_selected": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", action="append", type=Path)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE_RESULT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.evidence_dir or DEFAULT_EVIDENCE_DIRS, args.stage_result)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
