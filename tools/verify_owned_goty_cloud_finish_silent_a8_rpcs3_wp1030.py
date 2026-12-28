#!/usr/bin/env python3
"""Verify WP1030 silent ordinary A8 finish A/B evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common
import verify_owned_goty_cloud_passive_a8_rpcs3_wp1026 as pixel_common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "135225644eafda4f99720968759378d49d14a44fd7128b1e5d9e7c20edb1888b"
EXPECTED_LINKED_ELF_SHA256 = "f041f16490a196f5ca3d44b6d3ffc3d6fdb7e77d269aa4cc26d95dbf85c142b7"
A8_RESULT_PREFIX = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
WP1025_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/main-display-a8-verification.json"
)
WP1028_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001/cloud-finish-disabled-a8-verification.json"
)
WP1028_FRAME = (
    ROOT
    / "reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001/guest-door-transition-frame.ppm"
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


def anomalies(pixels: bytes) -> dict[str, set[int]]:
    return {
        "saturated": pixel_common.pixel_indices(
            pixels, lambda rgb: max(rgb) == 255 and min(rgb) == 0
        ),
        "high_chroma": pixel_common.pixel_indices(
            pixels, lambda rgb: max(rgb) - min(rgb) >= 192
        ),
    }


def verify(
    control_evidence_dir: Path,
    variant_evidence_dir: Path,
    control_stage_result_path: Path,
    variant_stage_result_path: Path,
) -> dict[str, object]:
    evidence_dirs = {
        "control": control_evidence_dir.resolve(strict=True),
        "variant": variant_evidence_dir.resolve(strict=True),
    }
    stage_paths = {
        "control": control_stage_result_path.resolve(strict=True),
        "variant": variant_stage_result_path.resolve(strict=True),
    }
    evidence = {
        mode: {
            "result": directory / "result.json",
            "tty": directory / "TTY.log",
            "frame": directory / "guest-door-transition-frame.ppm",
            "a8_marker": directory / "main-display-a8.txt",
            "native": directory / "sky-native-submission.txt",
            "cloud_contract": directory / "cloud-contract.txt",
        }
        for mode, directory in evidence_dirs.items()
    }
    for path in (
        *[path for mode in evidence.values() for path in mode.values()],
        *stage_paths.values(),
        BACKEND_SOURCE,
        WP1025_VERIFICATION,
        WP1028_VERIFICATION,
        WP1028_FRAME,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stages = {
        mode: json.loads(stage_paths[mode].read_text(encoding="utf-8-sig"))
        for mode in stage_paths
    }
    results = {
        mode: json.loads(evidence[mode]["result"].read_text(encoding="utf-8-sig"))
        for mode in evidence
    }
    ttys = {
        mode: evidence[mode]["tty"].read_text(encoding="utf-8", errors="replace")
        for mode in evidence
    }
    sentinels = {
        mode: set(stages[mode].get("enabled_sentinels", [])) for mode in stages
    }
    a8_records = {
        mode: common.records(
            evidence[mode]["a8_marker"].read_text(encoding="utf-8"),
            A8_RESULT_PREFIX,
        )
        for mode in evidence
    }
    native_draws = {
        mode: common.records(
            evidence[mode]["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX
        )
        for mode in evidence
    }

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for mode in evidence:
        width, height, pixels = common.read_ppm(evidence[mode]["frame"])
        dimensions[mode] = (width, height)
        images[mode] = pixels
    prior_width, prior_height, prior_pixels = common.read_ppm(WP1028_FRAME)
    dimensions["wp1028"] = (prior_width, prior_height)
    images["wp1028"] = prior_pixels
    width, height = dimensions["control"]
    anomaly_sets = {name: anomalies(pixels) for name, pixels in images.items()}
    frame_delta = common.pixel_delta(
        images["control"], images["variant"], width, height
    )
    prior_control_delta = common.pixel_delta(
        images["wp1028"], images["control"], width, height
    )
    wp1025 = json.loads(WP1025_VERIFICATION.read_text(encoding="utf-8"))
    wp1028 = json.loads(WP1028_VERIFICATION.read_text(encoding="utf-8"))

    source = BACKEND_SOURCE.read_text(encoding="utf-8")
    start = source.find("if (silentWp1030)")
    end = source.find("drawSky();", start)
    silent_segment = source[start : end + len("drawSky();")]

    checks: dict[str, bool] = {}
    checks["same_binary_content_and_a8_surface"] = (
        all(stages[mode].get("eboot_sha256") == EXPECTED_EBOOT_SHA256 for mode in stages)
        and all(
            stages[mode].get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
            for mode in stages
        )
        and stages["control"].get("owned_content_tree_sha256")
        == stages["variant"].get("owned_content_tree_sha256")
        == "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a"
        and all(stages[mode].get("main_display_surface_format") == "a8r8g8b8" for mode in stages)
    )
    checks["silent_stage_contract"] = (
        all(stages[mode].get("work_package") == "WP-1030" for mode in stages)
        and stages["control"].get("cloud_finish_silent_mode") == "control"
        and stages["variant"].get("cloud_finish_silent_mode") == "variant"
        and stages["control"].get("cloud_finish_silent_finish") is False
        and stages["variant"].get("cloud_finish_silent_finish") is True
        and all(
            stages[mode].get("cloud_finish_silent_stdout_record") is False
            and stages[mode].get("cloud_finish_silent_marker_write") is False
            and stages[mode].get("production_behavior_changed") is False
            for mode in stages
        )
    )
    checks["stage_difference_is_selector_replacement_only"] = (
        sentinels["control"] - sentinels["variant"]
        == {"wp1030-cloud-finish-silent-control.enabled"}
        and sentinels["variant"] - sentinels["control"]
        == {"wp1030-cloud-finish-silent-variant.enabled"}
    )
    checks["source_boundary_is_silent_finish_only"] = (
        start >= 0
        and end > start
        and silent_segment.count("rsxFinish(") == 1
        and "std::printf" not in silent_segment
        and "std::fprintf" not in silent_segment
        and "std::fopen" not in silent_segment
        and "rsxSetTransferImage" not in silent_segment
        and "captureWpCloudFrozenFrame" not in silent_segment
        and "rsxClearSurface" not in silent_segment
    )
    checks["runtime_contains_no_wp1030_or_matched_finish_io"] = all(
        "OPENMW_PS3_WP1030" not in ttys[mode]
        and "OPENMW_PS3_WP1029_CLOUD_FINISH_MATCHED" not in ttys[mode]
        and not (evidence_dirs[mode] / "cloud-finish-matched.txt").exists()
        and not (evidence_dirs[mode] / "cloud-finish-silent.txt").exists()
        for mode in evidence
    )
    checks["both_ordinary_routes_pass"] = all(route_passed(results[mode]) for mode in results)
    checks["a8_markers_are_identical"] = (
        all(len(a8_records[mode]) == 1 for mode in a8_records)
        and common.sha256_file(evidence["control"]["a8_marker"])
        == common.sha256_file(evidence["variant"]["a8_marker"])
        == "674062c2ddc195a7351a98d902bf3560097e184e63a525ed56577ff8aeedd57e"
    )
    checks["ordinary_sky_reaches_native_backend_both_modes"] = all(
        len(native_draws[mode]) == 2
        and [common.integer(record, "sky_pass") for record in native_draws[mode]] == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws[mode])
        for mode in native_draws
    )
    checks["prior_intermittent_signatures_are_retained"] = (
        wp1025.get("corruption", {}).get("a8_high_chroma_pixels") == 22291
        and wp1028.get("corruption", {}).get("finish_disabled_high_chroma_pixels") == 290
        and wp1028.get("corruption", {}).get("finish_disabled_saturated_primary_pixels") == 2
    )
    checks["both_silent_modes_are_signature_clean"] = (
        not anomaly_sets["control"]["high_chroma"]
        and not anomaly_sets["control"]["saturated"]
        and not anomaly_sets["variant"]["high_chroma"]
        and not anomaly_sets["variant"]["saturated"]
    )
    checks["frames_are_valid_and_materially_different"] = (
        all(value == (1280, 720) for value in dimensions.values())
        and frame_delta["changed_pixels"] == 898208
        and frame_delta["difference_bounds"] == [0, 0, 1279, 719]
        and frame_delta["maximum_channel_delta"] == 245
        and prior_control_delta["changed_pixels"] == 897833
    )
    checks["valid_ttys_and_no_fatal"] = all(
        not any(
            fatal.casefold() in ttys[mode].casefold()
            for fatal in ("OPENMW_PS3_FATAL", "Segmentation fault", "Unhandled exception", "std::bad_alloc")
        )
        for mode in ttys
    )
    checks["product_and_physical_claims_remain_open"] = all(
        stages[mode].get("rpcs3_only") is True
        and stages[mode].get("physical_ps3_evidence") is False
        for mode in stages
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1030",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "silent_control_and_finish_variant_both_clean_failure_intermittent",
        "evidence": {mode: str(evidence_dirs[mode]) for mode in evidence_dirs},
        "elapsed_seconds": {mode: results[mode].get("elapsed_seconds") for mode in results},
        "corruption": {
            "wp1025_high_chroma_pixels": 22291,
            "wp1028_high_chroma_pixels": 290,
            "silent_control_high_chroma_pixels": 0,
            "silent_control_saturated_primary_pixels": 0,
            "silent_variant_high_chroma_pixels": 0,
            "silent_variant_saturated_primary_pixels": 0,
        },
        "control_to_variant_frame_delta": frame_delta,
        "wp1028_to_silent_control_frame_delta": prior_control_delta,
        "finish_effect_observable": False,
        "finish_isolated_as_suppression_cause": False,
        "ordinary_a8_failure_is_intermittent": True,
        "repeated_control_sampling_required": True,
        "production_repair_selected": False,
        "hashes": {
            mode: {
                "frame_sha256": common.sha256_file(evidence[mode]["frame"]),
                "result_sha256": common.sha256_file(evidence[mode]["result"]),
                "tty_sha256": common.sha256_file(evidence[mode]["tty"]),
            }
            for mode in evidence
        },
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "repeat_same_binary_silent_a8_control_to_measure_failure_frequency",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-evidence-dir", type=Path, required=True)
    parser.add_argument("--variant-evidence-dir", type=Path, required=True)
    parser.add_argument("--control-stage-result", type=Path, required=True)
    parser.add_argument("--variant-stage-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.control_evidence_dir,
        args.variant_evidence_dir,
        args.control_stage_result,
        args.variant_stage_result,
    )
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
