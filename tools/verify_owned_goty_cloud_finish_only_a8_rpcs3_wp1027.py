#!/usr/bin/env python3
"""Verify WP1027 ordinary A8 finish-only synchronization evidence."""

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
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
WP1025_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/main-display-a8-verification.json"
)
WP1025_A8_FRAME = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/guest-door-transition-frame.ppm"
)


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-finish-only-a8.txt",
        "a8_marker": evidence_dir / "main-display-a8.txt",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    for path in (
        *paths.values(),
        stage_result_path,
        BACKEND_SOURCE,
        WP1025_VERIFICATION,
        WP1025_A8_FRAME,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    wp1025 = json.loads(WP1025_VERIFICATION.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    records = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    marker = records[0] if len(records) == 1 else {}
    a8_records = common.records(
        paths["a8_marker"].read_text(encoding="utf-8"), A8_RESULT_PREFIX
    )
    a8_marker = a8_records[0] if len(a8_records) == 1 else {}
    native_draws = common.records(
        paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX
    )
    sentinels = set(stage.get("enabled_sentinels", []))

    width, height, frame = common.read_ppm(paths["frame"])
    prior_width, prior_height, wp1025_a8_frame = common.read_ppm(WP1025_A8_FRAME)
    prior_final_delta = common.pixel_delta(wp1025_a8_frame, frame, width, height)
    saturated = pixel_common.pixel_indices(
        frame, lambda rgb: max(rgb) == 255 and min(rgb) == 0
    )
    high_chroma = pixel_common.pixel_indices(
        frame, lambda rgb: max(rgb) - min(rgb) >= 192
    )

    source = BACKEND_SOURCE.read_text(encoding="utf-8")
    finish_start = source.find("if (finishWp1027)")
    finish_end = source.find("drawSky();", finish_start)
    finish_segment = source[finish_start : finish_end + len("drawSky();")]

    absent_capture_paths = (
        evidence_dir / "cloud-passive-a8.txt",
        evidence_dir / "cloud-passive-a8-pre.ppm",
        evidence_dir / "cloud-passive-a8-post.ppm",
    )

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1027"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("main_display_surface_format") == "a8r8g8b8"
        and stage.get("main_display_a8_candidate_enabled") is True
        and stage.get("cloud_finish_only_a8_ordinary_production_draw") is True
        and stage.get("cloud_finish_only_a8_finish_before_draw") is True
        and stage.get("cloud_finish_only_a8_finish_count") == 1
        and stage.get("cloud_finish_only_a8_transfer") is False
        and stage.get("cloud_finish_only_a8_readback") is False
        and stage.get("cloud_finish_only_a8_duplicate_draw") is False
        and stage.get("cloud_finish_only_a8_clear") is False
        and stage.get("cloud_finish_only_a8_render_state_changed") is False
        and stage.get("diagnostic_behavior")
        == "release_disabled_finish_only_before_ordinary_draw"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1025-main-display-a8.enabled" in sentinels
        and "wp1027-cloud-finish-only-a8.enabled" in sentinels
        and "wp1026-cloud-passive-a8.enabled" not in sentinels
    )
    checks["ordinary_supported_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("passed") is True
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_post_transition_frame_world_draws") == 11
        and base.get("fatal_lines") == 0
        and base.get("cell_enomem_lines") == 0
    )
    checks["one_enabled_one_shot_record"] = (
        len(configs) == 1
        and common.integer(configs[0], "enabled") == 1
        and len(records) == 1
    )
    checks["finish_only_marker_is_exact"] = (
        common.integer(marker, "ordinary_production_draw") == 1
        and common.integer(marker, "finish_before_draw") == 1
        and common.integer(marker, "finish_count") == 1
        and common.integer(marker, "transfer") == 0
        and common.integer(marker, "readback") == 0
        and common.integer(marker, "duplicate_draw") == 0
        and common.integer(marker, "clear") == 0
        and common.integer(marker, "render_state_changed") == 0
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and marker.get("depth_func") == "lequal"
        and marker.get("fragment_program") == "sky"
        and marker.get("texture_binding") == "source"
        and marker.get("blend") == "source_alpha_one_minus_source_alpha"
        and marker.get("surface_format") == "a8r8g8b8"
    )
    checks["a8_surface_marker_is_exact"] = (
        len(a8_records) == 1
        and a8_marker.get("surface_scope") == "main_display_only"
        and a8_marker.get("surface_format") == "a8r8g8b8"
        and common.integer(a8_marker, "ordinary_submission") == 1
        and common.integer(a8_marker, "diagnostic_draw") == 0
        and common.integer(a8_marker, "diagnostic_clear") == 0
        and common.integer(a8_marker, "submission_readback") == 0
    )
    checks["no_passive_transfer_or_readback_artifact"] = all(
        not path.exists() for path in absent_capture_paths
    )
    checks["source_boundary_is_finish_then_draw_only"] = (
        finish_start >= 0
        and finish_end > finish_start
        and finish_segment.count("rsxFinish(") == 1
        and "rsxSetTransferImage" not in finish_segment
        and "captureWpCloudFrozenFrame" not in finish_segment
        and "rsxClearSurface" not in finish_segment
        and finish_segment.rstrip().endswith("drawSky();")
    )
    checks["ordinary_sky_reaches_native_backend"] = (
        len(native_draws) == 2
        and [common.integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws)
    )
    checks["wp1025_corruption_signature_is_retained_as_baseline"] = (
        wp1025.get("passed") is True
        and wp1025.get("corruption", {}).get("a8_high_chroma_pixels") == 22291
        and wp1025.get("corruption", {}).get("a8_saturated_primary_pixels") == 2255
    )
    checks["finish_only_run_suppresses_wp1025_signature"] = (
        not saturated and not high_chroma
    )
    checks["frames_are_valid_and_materially_different"] = (
        (width, height) == (1280, 720)
        and (prior_width, prior_height) == (1280, 720)
        and prior_final_delta["changed_pixels"] == 902541
        and prior_final_delta["difference_bounds"] == [0, 0, 1279, 719]
        and prior_final_delta["maximum_channel_delta"] == 252
    )
    checks["valid_tty_and_no_fatal"] = not any(
        fatal.casefold() in tty.casefold()
        for fatal in (
            "OPENMW_PS3_FATAL",
            "Segmentation fault",
            "Unhandled exception",
            "std::bad_alloc",
        )
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("production_behavior_changed") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1027",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "finish_only_run_suppresses_wp1025_high_chroma_signature",
        "evidence": str(evidence_dir),
        "elapsed_seconds": base.get("elapsed_seconds"),
        "corruption": {
            "wp1025_a8_high_chroma_pixels": 22291,
            "wp1025_a8_saturated_primary_pixels": 2255,
            "wp1027_high_chroma_pixels": len(high_chroma),
            "wp1027_high_chroma_bounds": pixel_common.bounds(high_chroma, width),
            "wp1027_saturated_primary_pixels": len(saturated),
            "wp1027_saturated_primary_bounds": pixel_common.bounds(saturated, width),
        },
        "wp1025_a8_final_to_wp1027_final": prior_final_delta,
        "finish_only_sufficient_in_accepted_run": True,
        "same_binary_disabled_control_pending": True,
        "production_repair_selected": False,
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_binary_a8_finish_disabled_control_against_wp1027_enabled_run",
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
