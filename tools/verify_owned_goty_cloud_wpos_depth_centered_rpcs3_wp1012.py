#!/usr/bin/env python3
"""Verify WP1012 centered high-gain cloud WPOS-depth evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "246c6f2bcef1d27d159f6db568c512f62dcbd1354507286f36942ad35f2a5c7a"
EXPECTED_LINKED_ELF_SHA256 = "347cd19613ff280442c7157bf27e17c06b8a69103835998af8c559f76504164f"
CONFIG_PREFIX = "OPENMW_PS3_WP1012_CLOUD_WPOS_DEPTH_CENTERED "
RESULT_PREFIX = "OPENMW_PS3_WP1012_CLOUD_WPOS_DEPTH_CENTERED_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
SHADER_SOURCE = ROOT / "platform/ps3/shader_pack/sources/diagnostic_wpos_depth_centered.fcg"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-wpos-depth-centered.txt",
        "control": evidence_dir / "cloud-wpos-depth-centered-control.ppm",
        "encoded": evidence_dir / "cloud-wpos-depth-centered-encoded.ppm",
        "raster": evidence_dir / "cloud-raster-candidates.txt",
        "native": evidence_dir / "sky-native-submission.txt",
    }
    for path in (*paths.values(), BACKEND_SOURCE, SHADER_SOURCE):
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

    width, height, control = common.read_ppm(paths["control"])
    encoded_width, encoded_height, encoded = common.read_ppm(paths["encoded"])
    control_hash = common.fnv1a64(control)
    encoded_hash = common.fnv1a64(encoded)
    delta = common.pixel_delta(control, encoded, width, height)
    changed_colors = collections.Counter(
        tuple(encoded[offset : offset + 3])
        for offset in range(0, len(encoded), 3)
        if encoded[offset : offset + 3] != control[offset : offset + 3]
    )
    red_histogram = collections.Counter(
        color[0] for color, count in changed_colors.items() for _ in range(count)
    )
    green_values = {color[1] for color in changed_colors}
    blue_values = {color[2] for color in changed_colors}
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1012"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_wpos_depth_centered_expected_pass") == 2
        and stage.get("cloud_wpos_depth_centered_same_submit") is True
        and stage.get("cloud_wpos_depth_centered_exact_geometry_mvp") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1012-cloud-wpos-depth-centered.enabled" in sentinels
        and not {
            "wp1010-cloud-depth-census.enabled",
            "wp1011-cloud-wpos-depth.enabled",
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
    checks["same_packet_exact_diagnostic_state"] = (
        common.integer(result, "same_packet") == 1
        and common.integer(result, "geometry") > 0
        and common.integer(result, "texture") > 0
        and common.integer(result, "vertices") == 65
        and common.integer(result, "indices") == 336
        and result.get("source_depth") == "lequal"
        and result.get("diagnostic_depth") == "disabled"
        and result.get("source_cull") == "back"
        and result.get("diagnostic_cull") == "none"
        and result.get("fragment_program") == "diagnostic_wpos_depth_centered"
    )
    checks["both_full_frame_readbacks_and_hashes_exact"] = (
        common.integer(result, "control_captured") == 1
        and common.integer(result, "encoded_captured") == 1
        and width == encoded_width == common.integer(result, "width") == 1280
        and height == encoded_height == common.integer(result, "height") == 720
        and int(result["control_hash"], 16) == control_hash
        and int(result["encoded_hash"], 16) == encoded_hash
    )
    checks["centered_encoding_pixel_delta_exact"] = (
        delta["changed_pixels"] == 385785
        and delta["total_pixels"] == 921600
        and delta["difference_bounds"] == [0, 0, 1279, 306]
        and delta["maximum_channel_delta"] == 228
    )
    checks["centered_palette_range_exact"] = (
        len(changed_colors) == 40
        and sorted(red_histogram) == list(range(203, 243))
        and sum(red_histogram.values()) == 385785
        and green_values == {0}
        and blue_values == {0}
    )
    checks["equality_and_positive_overshoot_ruled_out"] = (
        green_values == {0}
        and blue_values == {0}
        and max(red_histogram) < 255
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
    shader = SHADER_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_centered_shader_boundary"] = (
        "wp1012-cloud-wpos-depth-centered.enabled" in backend
        and "mDiagnosticWposDepthCenteredFragmentProgram" in backend
        and "fragmentPosition : WPOS" in shader
        and "(depth - 0.99) * 100.0" in shader
        and "(depth - 1.0) * 4096.0 + 0.5" in shader
        and "(depth - 1.0) * 262144.0 + 0.5" in shader
    )
    checks["valid_frame_and_no_fatal"] = (
        paths["frame"].stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(
            marker.casefold() in tty.casefold()
            for marker in ("OPENMW_PS3_FATAL", "Segmentation fault", "Unhandled exception", "std::bad_alloc")
        )
    )

    passed = all(checks.values())
    red_minimum = min(red_histogram)
    red_maximum = max(red_histogram)
    return {
        "schema_version": 1,
        "work_package": "WP-1012",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "wpos_depth_is_strictly_below_one_not_equal_or_overshoot",
        "evidence": str(evidence_dir),
        "pixel_comparison": delta,
        "centered_encoding": {
            "unique_rgb_values": len(changed_colors),
            "red_minimum": red_minimum,
            "red_maximum": red_maximum,
            "red_values_contiguous": sorted(red_histogram) == list(range(red_minimum, red_maximum + 1)),
            "green_values": sorted(green_values),
            "blue_values": sorted(blue_values),
            "approximate_depth_minimum_from_red": 0.99 + red_minimum / 25500.0,
            "approximate_depth_maximum_from_red": 0.99 + red_maximum / 25500.0,
            "equal_to_one": False,
            "positive_overshoot": False,
            "strictly_below_one": True,
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "encoded_ppm_sha256": common.sha256_file(paths["encoded"]),
        "production_behavior_changed": False,
        "correct_cloud_pixels_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_submit_depth_compare_function_lattice",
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
