#!/usr/bin/env python3
"""Verify WP1032 repeats of the exact previously failing WP1028 A8 control."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import verify_owned_goty_cloud_finish_silent_a8_rpcs3_wp1030 as pixel_common
import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common
import verify_owned_goty_main_display_a8_rpcs3_wp1025 as bounds_common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
EXPECTED_STAGE_RESULT_SHA256 = "8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc"
EXPECTED_A8_MARKER_SHA256 = "674062c2ddc195a7351a98d902bf3560097e184e63a525ed56577ff8aeedd57e"
EXPECTED_FRAME_SHA256 = [
    "70a5582a382a306b16475a034f88398bf23c6e9c53525cde0d1357187cf4d310",
    "9532f8a6526c50799864b22ac9639553940147752175db35c52f3252b6928b0a",
    "c9dbb3651792d5dc363a0d74be5b0656f7f0624c9b6cadb437702b4ae3a06997",
    "183cb99a926baaf82a82693f0db957374410daa0c4894c6039e0ccec6e8d6c58",
]
EXPECTED_RESULT_SHA256 = [
    "bb0975693361cfb0d758b73bbd9186206ec543d534ad26e5485bc1e3bf557e77",
    "d377ceff8f0d41eb6848fd08d5220d3d23638a5c17ff1aee3b098623d32888e5",
    "6084e4a1fb2c39793aed30c26e1b4335e63da5d6aa58d8d770d780d31ff7ba57",
    "0983119150e1e2601a09a7b376552e093f162c4185f94011687bfd30e7c1e8de",
]
EXPECTED_TTY_SHA256 = [
    "c6a0e6fadb9c4c93623ad46c420f0e56e13b66ac53020aa43e6981186f3e5db2",
    "053690c2f9712171e0811f4944928e5f9e71911aa60d1bc77dd0b6c093a217f7",
    "4251e1ec9995b763dcc2c168f35ceefa455f2c0a8a47f909c6461358915cdaf4",
    "ed9df698923737e205de3c7511738d6e45c2e243b00f2b31687abfc1ffcd3aaf",
]
DEFAULT_EVIDENCE_DIRS = [
    ROOT / "reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001",
    ROOT / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0001",
    ROOT / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0002",
    ROOT / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0003",
]
DEFAULT_STAGE_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1028-owned-goty-cloud-finish-disabled-a8-rpcs3-v1/result.json"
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
        raise ValueError("WP1032 requires the original WP1028 run and three repeats")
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
    if not stage_path.is_file():
        raise FileNotFoundError(stage_path)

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
        anomalies = pixel_common.anomalies(pixels)
        frames.append(
            {
                "evidence": str(directory),
                "elapsed_seconds": result.get("elapsed_seconds"),
                "width": width,
                "height": height,
                "high_chroma_pixels": len(anomalies["high_chroma"]),
                "high_chroma_bounds": bounds_common.bounds(
                    anomalies["high_chroma"], width
                ),
                "saturated_primary_pixels": len(anomalies["saturated"]),
                "saturated_primary_bounds": bounds_common.bounds(
                    anomalies["saturated"], width
                ),
                "frame_sha256": sha256_file(frame_path),
                "result_sha256": sha256_file(directory / "result.json"),
                "tty_sha256": sha256_file(directory / "TTY.log"),
            }
        )

    sentinels = set(stage.get("enabled_sentinels", []))
    failure_flags = [frame["high_chroma_pixels"] > 0 for frame in frames]
    failure_count = sum(failure_flags)
    repeat_failure_count = sum(failure_flags[1:])

    checks: dict[str, bool] = {}
    checks["exact_wp1028_stage_is_hash_pinned"] = (
        sha256_file(stage_path) == EXPECTED_STAGE_RESULT_SHA256
        and stage.get("work_package") == "WP-1028"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("main_display_surface_format") == "a8r8g8b8"
    )
    checks["finish_is_disabled_in_stage"] = (
        "wp1027-cloud-finish-only-a8.enabled" not in sentinels
        and stage.get("cloud_finish_only_a8_enabled") is False
        and stage.get("cloud_finish_only_a8_expected_record") is False
        and stage.get("cloud_finish_only_a8_sentinel_present") is False
        and stage.get("production_behavior_changed") is False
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
    checks["original_failure_is_exact"] = (
        frames[0]["high_chroma_pixels"] == 290
        and frames[0]["high_chroma_bounds"] == [64, 107, 926, 126]
        and frames[0]["saturated_primary_pixels"] == 2
        and frames[0]["saturated_primary_bounds"] == [85, 110, 750, 126]
    )
    checks["three_current_repeats_are_signature_clean"] = all(
        frame["high_chroma_pixels"] == 0
        and frame["saturated_primary_pixels"] == 0
        for frame in frames[1:]
    )
    checks["captures_are_independent_and_hash_pinned"] = (
        [frame["frame_sha256"] for frame in frames] == EXPECTED_FRAME_SHA256
        and [frame["result_sha256"] for frame in frames] == EXPECTED_RESULT_SHA256
        and [frame["tty_sha256"] for frame in frames] == EXPECTED_TTY_SHA256
        and len(set(frame["frame_sha256"] for frame in frames)) == len(frames)
    )
    checks["runtime_contains_no_finish_record"] = all(
        "OPENMW_PS3_WP1027_CLOUD_FINISH_ONLY" not in tty
        and not (directory / "cloud-finish-only.txt").exists()
        for directory, tty in zip(resolved, ttys, strict=True)
    )
    checks["signature_is_real_but_not_currently_reproducible"] = (
        failure_count == 1 and repeat_failure_count == 0
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("physical_hardware_target") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1032",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exact_wp1028_control_has_one_historical_failure_and_three_current_clean_repeats",
        "stage_result": str(stage_path),
        "stage_result_sha256": sha256_file(stage_path),
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "sample_count": len(frames),
        "route_pass_count": sum(route_passed(result) for result in results),
        "failure_count": failure_count,
        "observed_failure_rate": failure_count / len(frames),
        "current_repeat_count": len(frames) - 1,
        "current_repeat_failure_count": repeat_failure_count,
        "current_repeat_failure_rate": repeat_failure_count / (len(frames) - 1),
        "samples": frames,
        "positive_control_currently_reproduces_on_demand": False,
        "environment_or_temporal_variable_audit_required": True,
        "finish_effect_observable": False,
        "a8_production_repair_selected": False,
        "next_test": "diff_failing_and_clean_exact_wp1028_runtime_and_environment_evidence",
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
