#!/usr/bin/env python3
"""Verify WP1011 live cloud fragment WPOS-depth color evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "24039805195cbd8096ace7866121aa2dab8cd5a813f7ba4bc66515d5acd175e6"
EXPECTED_LINKED_ELF_SHA256 = "aa6034f1a001af0be5d04df15a188163347f0736e5547f13a59cfb8d3c821aa2"
CONFIG_PREFIX = "OPENMW_PS3_WP1011_CLOUD_WPOS_DEPTH "
RESULT_PREFIX = "OPENMW_PS3_WP1011_CLOUD_WPOS_DEPTH_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
SHADER_SOURCE = ROOT / "platform/ps3/shader_pack/sources/diagnostic_wpos_depth.fcg"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-wpos-depth.txt",
        "control": evidence_dir / "cloud-wpos-depth-control.ppm",
        "encoded": evidence_dir / "cloud-wpos-depth-encoded.ppm",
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
    palette = {color: count for color, count in sorted(changed_colors.items())}
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1011"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_wpos_depth_expected_pass") == 2
        and stage.get("cloud_wpos_depth_same_submit") is True
        and stage.get("cloud_wpos_depth_exact_geometry_mvp") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1011-cloud-wpos-depth.enabled" in sentinels
        and not {
            "wp1008-cloud-depth-disabled-ab.enabled",
            "wp1010-cloud-depth-census.enabled",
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
        and result.get("source_blend") == "alpha"
        and result.get("diagnostic_blend") == "disabled"
        and result.get("vertex_program") == "sky"
        and result.get("fragment_program") == "diagnostic_wpos_depth"
    )
    checks["both_full_frame_readbacks_and_hashes_exact"] = (
        common.integer(result, "control_captured") == 1
        and common.integer(result, "encoded_captured") == 1
        and width == encoded_width == common.integer(result, "width") == 1280
        and height == encoded_height == common.integer(result, "height") == 720
        and int(result["control_hash"], 16) == control_hash
        and int(result["encoded_hash"], 16) == encoded_hash
    )
    checks["wpos_encoding_pixel_delta_exact"] = (
        delta["changed_pixels"] == 386272
        and delta["total_pixels"] == 921600
        and delta["difference_bounds"] == [0, 0, 1279, 397]
        and delta["maximum_channel_delta"] == 255
    )
    checks["normalized_near_one_palette_exact"] = (
        palette == {(254, 1, 0): 3421, (255, 1, 0): 382851}
    )
    checks["raw_fixed_point_depth_scale_ruled_out"] = (
        all(color[0] >= 254 for color in palette)
        and {color[1] for color in palette} == {1}
        and {color[2] for color in palette} == {0}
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
    checks["release_disabled_shader_and_state_restore_boundary"] = all(
        token in backend
        for token in (
            "wp1011-cloud-wpos-depth.enabled",
            "mDiagnosticWposDepthFragmentProgram",
            "Wp1011CloudWposDepthControlImagePath",
            "Wp1011CloudWposDepthEncodedImagePath",
            "rsxSetDepthTestEnable(mContext, GCM_FALSE)",
            "rsxSetDepthTestEnable(mContext, GCM_TRUE)",
            "rsxSetBlendEnable(mContext, GCM_FALSE)",
            "rsxSetBlendEnable(mContext, GCM_TRUE)",
        )
    ) and all(
        token in shader
        for token in (
            "fragmentPosition : WPOS",
            "saturate(depth)",
            "saturate(depth / 256.0)",
            "saturate(depth / 16777215.0)",
        )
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
    return {
        "schema_version": 1,
        "work_package": "WP-1011",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "wpos_depth_is_normalized_near_one_not_raw_fixed_point",
        "evidence": str(evidence_dir),
        "same_submit_contract": {
            "geometry_handle": common.integer(result, "geometry"),
            "texture_handle": common.integer(result, "texture"),
            "vertices": common.integer(result, "vertices"),
            "indices": common.integer(result, "indices"),
            "vertex_program": "sky",
            "fragment_program": "diagnostic_wpos_depth",
            "depth_test": False,
            "culling": False,
            "blending": False,
        },
        "pixel_comparison": delta,
        "encoded_changed_palette": [
            {"rgb": list(color), "pixels": count}
            for color, count in sorted(palette.items())
        ],
        "scale_classification": {
            "normalized_red_minimum": min(color[0] for color in palette),
            "normalized_red_maximum": max(color[0] for color in palette),
            "div256_green_values": sorted({color[1] for color in palette}),
            "div16777215_blue_values": sorted({color[2] for color in palette}),
            "normalized_near_one": True,
            "raw_d24_or_large_fixed_point": False,
            "exactly_one_vs_small_overshoot_resolved": False,
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "encoded_ppm_sha256": common.sha256_file(paths["encoded"]),
        "production_behavior_changed": False,
        "correct_cloud_pixels_claimed": False,
        "correct_sky_rendering_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": "high_gain_centered_wpos_depth_encoding_around_one",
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
