#!/usr/bin/env python3
"""Verify matched WP1025 ordinary X8/A8 main-display evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "f75e53e6ad1748f9f1eb9a50746fca63c531da9f94a4ea12c9badb5bc5ff60ef"
EXPECTED_LINKED_ELF_SHA256 = "3fa3ee200c0d8827a25fc9f01f1bce7f49a3a9c611d646a4df3f212742d7f6db"
A8_RESULT_PREFIX = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
RENDER_DEVICE_SOURCE = ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
WP1024_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1024-cloud-a8-rebind-rpcs3-0001/cloud-a8-rebind-verification.json"
)


def pixel_indices(pixels: bytes, predicate) -> set[int]:
    return {
        offset // 3
        for offset in range(0, len(pixels), 3)
        if predicate(pixels[offset : offset + 3])
    }


def bounds(indices: set[int], width: int) -> list[int] | None:
    if not indices:
        return None
    xs = [index % width for index in indices]
    ys = [index // width for index in indices]
    return [min(xs), min(ys), max(xs), max(ys)]


def verify(
    x8_evidence_dir: Path,
    a8_evidence_dir: Path,
    x8_stage_result_path: Path,
    a8_stage_result_path: Path,
) -> dict[str, object]:
    x8_evidence_dir = x8_evidence_dir.resolve(strict=True)
    a8_evidence_dir = a8_evidence_dir.resolve(strict=True)
    x8_stage_result_path = x8_stage_result_path.resolve(strict=True)
    a8_stage_result_path = a8_stage_result_path.resolve(strict=True)
    evidence = {
        "x8": {
            "result": x8_evidence_dir / "result.json",
            "tty": x8_evidence_dir / "TTY.log",
            "frame": x8_evidence_dir / "guest-door-transition-frame.ppm",
            "native": x8_evidence_dir / "sky-native-submission.txt",
            "cloud_contract": x8_evidence_dir / "cloud-contract.txt",
            "a8_marker": x8_evidence_dir / "main-display-a8.txt",
        },
        "a8": {
            "result": a8_evidence_dir / "result.json",
            "tty": a8_evidence_dir / "TTY.log",
            "frame": a8_evidence_dir / "guest-door-transition-frame.ppm",
            "native": a8_evidence_dir / "sky-native-submission.txt",
            "cloud_contract": a8_evidence_dir / "cloud-contract.txt",
            "a8_marker": a8_evidence_dir / "main-display-a8.txt",
        },
    }
    required_paths = [
        evidence[mode][name]
        for mode in ("x8", "a8")
        for name in ("result", "tty", "frame", "native", "cloud_contract")
    ]
    required_paths.extend(
        (
            evidence["a8"]["a8_marker"],
            x8_stage_result_path,
            a8_stage_result_path,
            RENDER_DEVICE_SOURCE,
            BACKEND_SOURCE,
            WP1024_VERIFICATION,
        )
    )
    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    stages = {
        "x8": json.loads(x8_stage_result_path.read_text(encoding="utf-8-sig")),
        "a8": json.loads(a8_stage_result_path.read_text(encoding="utf-8-sig")),
    }
    results = {
        mode: json.loads(evidence[mode]["result"].read_text(encoding="utf-8-sig"))
        for mode in ("x8", "a8")
    }
    ttys = {
        mode: evidence[mode]["tty"].read_text(encoding="utf-8", errors="replace")
        for mode in ("x8", "a8")
    }
    wp1024 = json.loads(WP1024_VERIFICATION.read_text(encoding="utf-8"))
    marker_records = common.records(
        evidence["a8"]["a8_marker"].read_text(encoding="utf-8"), A8_RESULT_PREFIX
    )
    marker = marker_records[0] if len(marker_records) == 1 else {}
    native_draws = {
        mode: common.records(
            evidence[mode]["native"].read_text(encoding="utf-8"),
            NATIVE_DRAW_PREFIX,
        )
        for mode in ("x8", "a8")
    }

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for mode in ("x8", "a8"):
        width, height, pixels = common.read_ppm(evidence[mode]["frame"])
        dimensions[mode] = (width, height)
        images[mode] = pixels
    width, height = dimensions["x8"]
    frame_delta = common.pixel_delta(images["x8"], images["a8"], width, height)
    saturated_primary = {
        mode: pixel_indices(
            images[mode], lambda rgb: max(rgb) == 255 and min(rgb) == 0
        )
        for mode in ("x8", "a8")
    }
    high_chroma = {
        mode: pixel_indices(
            images[mode], lambda rgb: max(rgb) - min(rgb) >= 192
        )
        for mode in ("x8", "a8")
    }
    x8_sentinels = set(stages["x8"].get("enabled_sentinels", []))
    a8_sentinels = set(stages["a8"].get("enabled_sentinels", []))
    prohibited_cloud_diagnostics = {
        "wp1017-cloud-passive-contribution.enabled",
        "wp1019-cloud-fragment-inputs.enabled",
        "wp1020-cloud-final-output.enabled",
        "wp1021-cloud-late-blend-reassert.enabled",
        "wp1022-cloud-production-alpha.enabled",
        "wp1023-cloud-a8-blend.enabled",
        "wp1024-cloud-a8-rebind.enabled",
    }

    checks: dict[str, bool] = {}
    checks["matched_stage_contract"] = (
        all(stages[mode].get("work_package") == "WP-1025" for mode in stages)
        and all(
            stages[mode].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            and stages[mode].get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
            and stages[mode].get("ordinary_cloud_submission") is True
            and stages[mode].get("diagnostic_cloud_draw") is False
            and stages[mode].get("diagnostic_cloud_clear") is False
            and stages[mode].get("diagnostic_cloud_submission_readback") is False
            and stages[mode].get("diagnostic_draw_or_shader_sentinel_present") is False
            and stages[mode].get("production_behavior_changed") is False
            and stages[mode].get("physical_hardware_target") is False
            for mode in stages
        )
        and stages["x8"].get("main_display_surface_mode") == "x8"
        and stages["x8"].get("main_display_surface_format") == "x8r8g8b8"
        and stages["x8"].get("main_display_a8_candidate_enabled") is False
        and stages["a8"].get("main_display_surface_mode") == "a8"
        and stages["a8"].get("main_display_surface_format") == "a8r8g8b8"
        and stages["a8"].get("main_display_a8_candidate_enabled") is True
    )
    checks["stage_difference_is_a8_sentinel_only"] = (
        stages["x8"].get("owned_content_tree_sha256")
        == stages["a8"].get("owned_content_tree_sha256")
        == "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a"
        and a8_sentinels - x8_sentinels == {"wp1025-main-display-a8.enabled"}
        and not (x8_sentinels - a8_sentinels)
        and not prohibited_cloud_diagnostics.intersection(x8_sentinels)
        and not prohibited_cloud_diagnostics.intersection(a8_sentinels)
    )
    checks["both_ordinary_routes_pass"] = all(
        results[mode].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and results[mode].get("passed") is True
        and results[mode].get("wp961_gate_passed") is True
        and results[mode].get("wp961_destination_grid_x") == 16
        and results[mode].get("wp961_destination_grid_y") == 4
        and results[mode].get("wp961_post_transition_frame_world_draws") == 11
        and results[mode].get("fatal_lines") == 0
        and results[mode].get("cell_enomem_lines") == 0
        for mode in ("x8", "a8")
    )
    checks["a8_marker_exact_and_control_absent"] = (
        not evidence["x8"]["a8_marker"].exists()
        and len(marker_records) == 1
        and common.integer(marker, "enabled") == 1
        and marker.get("surface_scope") == "main_display_only"
        and marker.get("surface_format") == "a8r8g8b8"
        and common.integer(marker, "same_storage") == 1
        and common.integer(marker, "ordinary_submission") == 1
        and common.integer(marker, "diagnostic_draw") == 0
        and common.integer(marker, "diagnostic_clear") == 0
        and common.integer(marker, "submission_readback") == 0
    )
    checks["ordinary_sky_reaches_native_backend_both_modes"] = all(
        len(native_draws[mode]) == 2
        and [common.integer(record, "sky_pass") for record in native_draws[mode]]
        == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws[mode])
        for mode in ("x8", "a8")
    )
    checks["frames_are_valid_and_materially_different"] = (
        dimensions == {"x8": (1280, 720), "a8": (1280, 720)}
        and frame_delta["changed_pixels"] == 912416
        and frame_delta["difference_bounds"] == [0, 0, 1279, 719]
        and frame_delta["maximum_channel_delta"] == 233
    )
    checks["a8_exposes_top_scanline_high_chroma_corruption"] = (
        len(saturated_primary["x8"]) == 0
        and len(saturated_primary["a8"]) == 2255
        and len(high_chroma["x8"]) == 0
        and len(high_chroma["a8"]) == 22291
        and bounds(saturated_primary["a8"], width) == [0, 1, 1017, 133]
        and bounds(high_chroma["a8"], width) == [0, 1, 1023, 133]
    )
    render_device = RENDER_DEVICE_SOURCE.read_text(encoding="utf-8")
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_surface_only_source_boundary"] = (
        "wp1025-main-display-a8.enabled" in render_device
        and "surface_scope=main_display_only" in render_device
        and "ordinary_submission=1 diagnostic_draw=0" in render_device
        and "GCM_SURFACE_A8R8G8B8" in render_device
        and "wp1025-main-display-a8.enabled" not in backend
    )
    checks["wp1024_exact_draw_motivation_is_retained"] = (
        wp1024.get("passed") is True
        and wp1024.get("a8_is_proved_source_alpha_blending_within_one_lsb") is True
        and wp1024.get("physical_ps3_evidence") is False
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
        for mode in ("x8", "a8")
    )
    checks["product_and_physical_claims_remain_open"] = all(
        stages[mode].get("rpcs3_only") is True
        and stages[mode].get("physical_ps3_evidence") is False
        for mode in stages
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1025",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "ordinary_a8_route_passes_but_exposes_top_scanline_high_chroma_corruption",
        "evidence": {
            "x8": str(x8_evidence_dir),
            "a8": str(a8_evidence_dir),
        },
        "frame_delta": frame_delta,
        "corruption": {
            "x8_saturated_primary_pixels": len(saturated_primary["x8"]),
            "a8_saturated_primary_pixels": len(saturated_primary["a8"]),
            "a8_saturated_primary_bounds": bounds(saturated_primary["a8"], width),
            "x8_high_chroma_pixels": len(high_chroma["x8"]),
            "a8_high_chroma_pixels": len(high_chroma["a8"]),
            "a8_high_chroma_bounds": bounds(high_chroma["a8"], width),
            "ordinary_a8_frame_acceptable": False,
        },
        "elapsed_seconds": {
            mode: results[mode].get("elapsed_seconds") for mode in ("x8", "a8")
        },
        "hashes": {
            mode: {
                "frame_sha256": common.sha256_file(evidence[mode]["frame"]),
                "tty_sha256": common.sha256_file(evidence[mode]["tty"]),
                "result_sha256": common.sha256_file(evidence[mode]["result"]),
            }
            for mode in ("x8", "a8")
        },
        "a8_marker_sha256": common.sha256_file(evidence["a8"]["a8_marker"]),
        "production_repair_selected": False,
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "passively_capture_before_and_after_ordinary_a8_cloud_draw_to_localize_scanline_corruption",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--x8-evidence-dir", type=Path, required=True)
    parser.add_argument("--a8-evidence-dir", type=Path, required=True)
    parser.add_argument("--x8-stage-result", type=Path, required=True)
    parser.add_argument("--a8-stage-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.x8_evidence_dir,
        args.a8_evidence_dir,
        args.x8_stage_result,
        args.a8_stage_result,
    )
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
