#!/usr/bin/env python3
"""Verify WP1010 pre-cloud depth-surface census evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "8edb4ddb512adca740a2fd2779897d221c087de11ad7fcad1fc65020f3a8241b"
EXPECTED_LINKED_ELF_SHA256 = "7c09bb1f3f8fcd5845854ed73569c1bb87412da6c7389d443ace17b3fe6552db"
CONFIG_PREFIX = "OPENMW_PS3_WP1010_CLOUD_DEPTH_CENSUS "
RESULT_PREFIX = "OPENMW_PS3_WP1010_CLOUD_DEPTH_CENSUS_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"


def floating(record: dict[str, str], key: str) -> float:
    try:
        return float(record[key])
    except (KeyError, ValueError) as exc:
        raise ValueError(f"invalid or missing float field {key!r}") from exc


def hexadecimal(record: dict[str, str], key: str) -> int:
    try:
        return int(record[key], 16)
    except (KeyError, ValueError) as exc:
        raise ValueError(f"invalid or missing hexadecimal field {key!r}") from exc


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-depth-census.txt",
        "raster": evidence_dir / "cloud-raster-candidates.txt",
        "native": evidence_dir / "sky-native-submission.txt",
    }
    for path in (*paths.values(), BACKEND_SOURCE):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    results = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    raster_draws = common.records(paths["raster"].read_text(encoding="utf-8"), RASTER_PREFIX)
    native_draws = common.records(paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX)
    result = results[0] if len(results) == 1 else {}
    raster = raster_draws[0] if len(raster_draws) == 1 else {}
    sentinels = set(stage.get("enabled_sentinels", []))

    width = common.integer(result, "width")
    height = common.integer(result, "height")
    pixels = common.integer(result, "pixels")
    clear_pixels = common.integer(result, "clear_pixels")
    zero_pixels = common.integer(result, "zero_pixels")
    minimum = hexadecimal(result, "min_depth24")
    maximum = hexadecimal(result, "max_depth24")
    top_pixels = common.integer(result, "top_pixels")
    top_clear = common.integer(result, "top_clear_pixels")
    top_zero = common.integer(result, "top_zero_pixels")
    top_minimum = hexadecimal(result, "top_min_depth24")
    top_maximum = hexadecimal(result, "top_max_depth24")
    projected_minimum = floating(result, "projected_window_min")
    projected_maximum = floating(result, "projected_window_max")
    projected_depth_minimum = hexadecimal(result, "projected_depth24_min")
    projected_depth_maximum = hexadecimal(result, "projected_depth24_max")

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1010"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_depth_census_expected_pass") == 2
        and stage.get("cloud_depth_census_before_draw") is True
        and stage.get("cloud_depth_source_compare") == "less_equal"
        and stage.get("cloud_depth_source_write") is False
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1010-cloud-depth-census.enabled" in sentinels
        and not {
            "wp1006-cloud-frozen-pixel-ab.enabled",
            "wp1007-cloud-cull-disabled-ab.enabled",
            "wp1008-cloud-depth-disabled-ab.enabled",
        }.intersection(sentinels)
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
        and len(results) == 1
    )
    checks["full_depth_surface_captured"] = (
        common.integer(result, "captured") == 1
        and width == 1280
        and height == 720
        and pixels == width * height == 921600
        and common.integer(result, "depth_pitch") >= width * 4
        and hexadecimal(result, "depth_hash") != 0
    )
    checks["full_depth_census_is_coherent"] = (
        0 <= clear_pixels <= pixels
        and 0 <= zero_pixels <= pixels
        and 0 <= minimum <= maximum <= 0xFFFFFF
        and minimum <= (hexadecimal(result, "first_raw") >> 8) <= maximum
    )
    checks["wp1008_changed_band_census_is_exact"] = (
        top_pixels == width * 267 == 341760
        and 0 <= top_clear <= top_pixels
        and 0 <= top_zero <= top_pixels
        and 0 <= top_minimum <= top_maximum <= 0xFFFFFF
    )
    rounded_projected_minimum = int(max(0.0, min(1.0, projected_minimum)) * 0xFFFFFF + 0.5)
    rounded_projected_maximum = int(max(0.0, min(1.0, projected_maximum)) * 0xFFFFFF + 0.5)
    checks["projected_cloud_depth_contract_is_exact"] = (
        common.integer(result, "vertices") == 65
        and common.integer(result, "projected_finite") == 65
        and common.integer(result, "projected_positive_w") == 32
        and 0.0 <= projected_minimum <= projected_maximum <= 1.0
        and projected_depth_minimum == rounded_projected_minimum
        and projected_depth_maximum == rounded_projected_maximum
    )
    checks["source_cloud_contract_retained"] = (
        len(raster_draws) == 1
        and common.integer(raster, "visible_triangles") == 21
        and common.integer(raster, "visible_alpha_triangles") == 21
        and common.integer(raster, "culled") == 21
    )
    checks["cloud_reaches_native_backend"] = (
        len(native_draws) == 2
        and [common.integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws)
        and common.integer(native_draws[1], "vertices") == 65
        and common.integer(native_draws[1], "indices") == 336
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    branch_start = backend.index("if (wp1010Enabled && !wp1010Completed")
    branch_end = backend.index("else if (wp1006Enabled", branch_start)
    branch = backend[branch_start:branch_end]
    checks["release_disabled_pre_draw_read_only_boundary"] = (
        "wp1010-cloud-depth-census.enabled" in backend
        and "captureWp1010DepthCensus" in branch
        and branch.index("captureWp1010DepthCensus") < branch.rindex("drawSky();")
        and "rsxSetDepthTestEnable" not in branch
        and "rsxSetDepthWriteEnable" not in branch
        and "rsxSetDepthFunc" not in branch
        and "rsxSetCullFace" not in branch
    )
    checks["valid_frame_and_no_fatal"] = (
        paths["frame"].stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(
            marker.casefold() in tty.casefold()
            for marker in (
                "OPENMW_PS3_FATAL",
                "Segmentation fault",
                "Unhandled exception",
                "std::bad_alloc",
            )
        )
    )

    passed = all(checks.values())
    top_nonclear = top_pixels - top_clear
    if top_clear == top_pixels and projected_maximum <= 1.0:
        classification = "source_lequal_should_pass_clear_depth_but_rsx_rejects"
        next_test = "encode_actual_rsx_cloud_fragment_depth_as_color"
    elif top_clear * 20 >= top_pixels * 19 and projected_maximum <= 1.0:
        classification = "mostly_clear_cloud_band_does_not_explain_total_depth_rejection"
        next_test = "encode_actual_rsx_cloud_fragment_depth_as_color"
    else:
        classification = "precloud_depth_surface_contains_broad_nonclear_cloud_band"
        next_test = "census_depth_before_and_after_atmosphere_pass"

    return {
        "schema_version": 1,
        "work_package": "WP-1010",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": classification,
        "evidence": str(evidence_dir),
        "depth_surface": {
            "width": width,
            "height": height,
            "pixels": pixels,
            "first_raw": result.get("first_raw"),
            "minimum_depth24": f"{minimum:06x}",
            "maximum_depth24": f"{maximum:06x}",
            "clear_pixels": clear_pixels,
            "zero_pixels": zero_pixels,
            "fnv1a64": result.get("depth_hash"),
        },
        "wp1008_changed_band": {
            "y_min": 0,
            "y_max": 266,
            "pixels": top_pixels,
            "clear_pixels": top_clear,
            "nonclear_pixels": top_nonclear,
            "clear_fraction": top_clear / top_pixels,
            "zero_pixels": top_zero,
            "minimum_depth24": f"{top_minimum:06x}",
            "maximum_depth24": f"{top_maximum:06x}",
        },
        "projected_cloud": {
            "vertices": common.integer(result, "vertices"),
            "finite_vertices": common.integer(result, "projected_finite"),
            "positive_w_vertices": common.integer(result, "projected_positive_w"),
            "window_depth_minimum": projected_minimum,
            "window_depth_maximum": projected_maximum,
            "depth24_minimum": f"{projected_depth_minimum:06x}",
            "depth24_maximum": f"{projected_depth_maximum:06x}",
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "production_behavior_changed": False,
        "correct_cloud_pixels_claimed": False,
        "correct_sky_rendering_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": next_test,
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
