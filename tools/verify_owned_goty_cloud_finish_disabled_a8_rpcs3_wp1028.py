#!/usr/bin/env python3
"""Verify the WP1028 same-EBOOT A8 finish-disabled control."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common
import verify_owned_goty_cloud_passive_a8_rpcs3_wp1026 as pixel_common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
EXPECTED_LINKED_ELF_SHA256 = "81c743e2caeede7c6a82bec6c022b924c532e9873cfd4c76f06349912948f4ad"
CONFIG_PREFIX = "OPENMW_PS3_WP1027_CLOUD_FINISH_ONLY_A8 "
RESULT_PREFIX = "OPENMW_PS3_WP1027_CLOUD_FINISH_ONLY_A8_RESULT "
A8_RESULT_PREFIX = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
WP1025_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/main-display-a8-verification.json"
)
WP1025_A8_FRAME = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/guest-door-transition-frame.ppm"
)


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


def anomaly_sets(pixels: bytes) -> dict[str, set[int]]:
    return {
        "saturated": pixel_common.pixel_indices(
            pixels, lambda rgb: max(rgb) == 255 and min(rgb) == 0
        ),
        "high_chroma": pixel_common.pixel_indices(
            pixels, lambda rgb: max(rgb) - min(rgb) >= 192
        ),
    }


def verify(
    enabled_evidence_dir: Path,
    disabled_evidence_dir: Path,
    enabled_stage_result_path: Path,
    disabled_stage_result_path: Path,
) -> dict[str, object]:
    enabled_evidence_dir = enabled_evidence_dir.resolve(strict=True)
    disabled_evidence_dir = disabled_evidence_dir.resolve(strict=True)
    enabled_stage_result_path = enabled_stage_result_path.resolve(strict=True)
    disabled_stage_result_path = disabled_stage_result_path.resolve(strict=True)
    evidence_dirs = {
        "enabled": enabled_evidence_dir,
        "disabled": disabled_evidence_dir,
    }
    evidence = {
        mode: {
            "result": directory / "result.json",
            "tty": directory / "TTY.log",
            "frame": directory / "guest-door-transition-frame.ppm",
            "finish_marker": directory / "cloud-finish-only-a8.txt",
            "a8_marker": directory / "main-display-a8.txt",
            "native": directory / "sky-native-submission.txt",
            "cloud_contract": directory / "cloud-contract.txt",
        }
        for mode, directory in evidence_dirs.items()
    }
    required = [
        evidence[mode][name]
        for mode in ("enabled", "disabled")
        for name in ("result", "tty", "frame", "a8_marker", "native", "cloud_contract")
    ]
    required.extend(
        (
            evidence["enabled"]["finish_marker"],
            enabled_stage_result_path,
            disabled_stage_result_path,
            WP1025_VERIFICATION,
            WP1025_A8_FRAME,
        )
    )
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    stages = {
        "enabled": json.loads(enabled_stage_result_path.read_text(encoding="utf-8-sig")),
        "disabled": json.loads(disabled_stage_result_path.read_text(encoding="utf-8-sig")),
    }
    results = {
        mode: json.loads(evidence[mode]["result"].read_text(encoding="utf-8-sig"))
        for mode in ("enabled", "disabled")
    }
    ttys = {
        mode: evidence[mode]["tty"].read_text(encoding="utf-8", errors="replace")
        for mode in ("enabled", "disabled")
    }
    sentinels = {
        mode: set(stages[mode].get("enabled_sentinels", []))
        for mode in ("enabled", "disabled")
    }
    configs = {
        mode: common.records(ttys[mode], CONFIG_PREFIX)
        for mode in ("enabled", "disabled")
    }
    finish_records = common.records(
        evidence["enabled"]["finish_marker"].read_text(encoding="utf-8"),
        RESULT_PREFIX,
    )
    finish_marker = finish_records[0] if len(finish_records) == 1 else {}
    a8_records = {
        mode: common.records(
            evidence[mode]["a8_marker"].read_text(encoding="utf-8"),
            A8_RESULT_PREFIX,
        )
        for mode in ("enabled", "disabled")
    }
    native_draws = {
        mode: common.records(
            evidence[mode]["native"].read_text(encoding="utf-8"),
            NATIVE_DRAW_PREFIX,
        )
        for mode in ("enabled", "disabled")
    }

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for mode in ("enabled", "disabled"):
        width, height, pixels = common.read_ppm(evidence[mode]["frame"])
        dimensions[mode] = (width, height)
        images[mode] = pixels
    prior_width, prior_height, prior_pixels = common.read_ppm(WP1025_A8_FRAME)
    dimensions["wp1025"] = (prior_width, prior_height)
    images["wp1025"] = prior_pixels
    width, height = dimensions["disabled"]
    anomalies = {name: anomaly_sets(pixels) for name, pixels in images.items()}
    enabled_disabled_delta = common.pixel_delta(
        images["enabled"], images["disabled"], width, height
    )
    prior_disabled_delta = common.pixel_delta(
        images["wp1025"], images["disabled"], width, height
    )
    high_chroma_overlap = len(
        anomalies["wp1025"]["high_chroma"]
        & anomalies["disabled"]["high_chroma"]
    )
    saturated_overlap = len(
        anomalies["wp1025"]["saturated"]
        & anomalies["disabled"]["saturated"]
    )
    wp1025 = json.loads(WP1025_VERIFICATION.read_text(encoding="utf-8"))

    checks: dict[str, bool] = {}
    checks["same_binary_and_owner_content"] = (
        stages["enabled"].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stages["disabled"].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stages["enabled"].get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stages["disabled"].get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stages["enabled"].get("owned_content_tree_sha256")
        == stages["disabled"].get("owned_content_tree_sha256")
        == "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a"
    )
    checks["matched_stage_contract"] = (
        stages["enabled"].get("work_package") == "WP-1027"
        and stages["disabled"].get("work_package") == "WP-1028"
        and stages["enabled"].get("main_display_surface_format") == "a8r8g8b8"
        and stages["disabled"].get("main_display_surface_format") == "a8r8g8b8"
        and stages["enabled"].get("production_behavior_changed") is False
        and stages["disabled"].get("production_behavior_changed") is False
        and stages["disabled"].get("same_eboot_as_wp1027_enabled_run") is True
        and stages["disabled"].get("cloud_finish_only_a8_enabled") is False
    )
    checks["stage_difference_is_finish_sentinel_only"] = (
        sentinels["enabled"] - sentinels["disabled"]
        == {"wp1027-cloud-finish-only-a8.enabled"}
        and not (sentinels["disabled"] - sentinels["enabled"])
    )
    checks["both_ordinary_routes_pass"] = all(
        route_passed(results[mode]) for mode in ("enabled", "disabled")
    )
    checks["finish_record_enabled_and_absent_in_control"] = (
        len(configs["enabled"]) == 1
        and common.integer(configs["enabled"][0], "enabled") == 1
        and len(finish_records) == 1
        and common.integer(finish_marker, "finish_before_draw") == 1
        and common.integer(finish_marker, "finish_count") == 1
        and common.integer(finish_marker, "transfer") == 0
        and common.integer(finish_marker, "readback") == 0
        and not configs["disabled"]
        and not evidence["disabled"]["finish_marker"].exists()
    )
    checks["a8_markers_are_identical"] = (
        all(len(a8_records[mode]) == 1 for mode in ("enabled", "disabled"))
        and common.sha256_file(evidence["enabled"]["a8_marker"])
        == common.sha256_file(evidence["disabled"]["a8_marker"])
        == "674062c2ddc195a7351a98d902bf3560097e184e63a525ed56577ff8aeedd57e"
    )
    checks["ordinary_sky_reaches_native_backend_both_modes"] = all(
        len(native_draws[mode]) == 2
        and [common.integer(record, "sky_pass") for record in native_draws[mode]]
        == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws[mode])
        for mode in ("enabled", "disabled")
    )
    checks["wp1025_signature_baseline_is_exact"] = (
        wp1025.get("passed") is True
        and wp1025.get("corruption", {}).get("a8_high_chroma_pixels") == 22291
        and wp1025.get("corruption", {}).get("a8_saturated_primary_pixels") == 2255
    )
    checks["finish_enabled_suppresses_signature"] = (
        not anomalies["enabled"]["high_chroma"]
        and not anomalies["enabled"]["saturated"]
    )
    checks["finish_disabled_reproduces_reduced_top_band_signature"] = (
        len(anomalies["disabled"]["high_chroma"]) == 290
        and pixel_common.bounds(anomalies["disabled"]["high_chroma"], width)
        == [64, 107, 926, 126]
        and len(anomalies["disabled"]["saturated"]) == 2
        and pixel_common.bounds(anomalies["disabled"]["saturated"], width)
        == [85, 110, 750, 126]
        and high_chroma_overlap == 49
    )
    checks["frames_are_valid_and_materially_different"] = (
        all(value == (1280, 720) for value in dimensions.values())
        and enabled_disabled_delta["changed_pixels"] == 905541
        and enabled_disabled_delta["difference_bounds"] == [0, 0, 1279, 719]
        and enabled_disabled_delta["maximum_channel_delta"] == 235
        and prior_disabled_delta["changed_pixels"] == 898333
    )
    checks["valid_ttys_and_no_fatal"] = all(
        not any(
            fatal.casefold() in ttys[mode].casefold()
            for fatal in (
                "OPENMW_PS3_FATAL",
                "Segmentation fault",
                "Unhandled exception",
                "std::bad_alloc",
            )
        )
        for mode in ("enabled", "disabled")
    )
    checks["product_and_physical_claims_remain_open"] = all(
        stages[mode].get("rpcs3_only") is True
        and stages[mode].get("physical_ps3_evidence") is False
        for mode in ("enabled", "disabled")
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1028",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "same_binary_finish_disabled_control_reproduces_reduced_top_band_high_chroma_signature",
        "evidence": {mode: str(evidence_dirs[mode]) for mode in evidence_dirs},
        "elapsed_seconds": {
            mode: results[mode].get("elapsed_seconds") for mode in results
        },
        "corruption": {
            "wp1025_high_chroma_pixels": 22291,
            "wp1025_saturated_primary_pixels": 2255,
            "finish_enabled_high_chroma_pixels": 0,
            "finish_enabled_saturated_primary_pixels": 0,
            "finish_disabled_high_chroma_pixels": 290,
            "finish_disabled_high_chroma_bounds": [64, 107, 926, 126],
            "finish_disabled_saturated_primary_pixels": 2,
            "finish_disabled_saturated_primary_bounds": [85, 110, 750, 126],
            "disabled_wp1025_high_chroma_location_overlap": high_chroma_overlap,
            "disabled_wp1025_saturated_location_overlap": saturated_overlap,
            "severity_is_timing_dependent": True,
        },
        "enabled_to_disabled_frame_delta": enabled_disabled_delta,
        "wp1025_to_disabled_frame_delta": prior_disabled_delta,
        "finish_before_first_a8_cloud_draw_is_causal_candidate": True,
        "production_repair_selected": False,
        "hashes": {
            mode: {
                "frame_sha256": common.sha256_file(evidence[mode]["frame"]),
                "result_sha256": common.sha256_file(evidence[mode]["result"]),
                "tty_sha256": common.sha256_file(evidence[mode]["tty"]),
            }
            for mode in ("enabled", "disabled")
        },
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_binary_equal_instrumentation_finish_ab_before_production_promotion",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enabled-evidence-dir", type=Path, required=True)
    parser.add_argument("--disabled-evidence-dir", type=Path, required=True)
    parser.add_argument("--enabled-stage-result", type=Path, required=True)
    parser.add_argument("--disabled-stage-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.enabled_evidence_dir,
        args.disabled_evidence_dir,
        args.enabled_stage_result,
        args.disabled_stage_result,
    )
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
