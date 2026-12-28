#!/usr/bin/env python3
"""Verify WP1015 exact late cloud depth-state reassertion A/B evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "133500f4f22d33c5d7ae2d8a8a47d54a4038e40a42c2065533924e062f709006"
EXPECTED_LINKED_ELF_SHA256 = "ff8e8bcfa1521107e59938f22805a226b070115c51b59a58b8fbe4b9ddea8551"
CONFIG_PREFIX = "OPENMW_PS3_WP1015_CLOUD_LATE_DEPTH_REASSERT "
RESULT_PREFIX = "OPENMW_PS3_WP1015_CLOUD_LATE_DEPTH_REASSERT_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
PRIOR_WP1007 = ROOT / "reports/runtime/wp1007-cloud-cull-disabled-ab-rpcs3-0001/cloud-cull-disabled-ab-verification.json"
PRIOR_WP1014 = ROOT / "reports/runtime/wp1014-cloud-fragment-depth-blend-atlas-rpcs3-0001/cloud-fragment-depth-blend-atlas-verification.json"


def changed_palette(control: bytes, variant: bytes) -> tuple[collections.Counter, collections.Counter]:
    colors: collections.Counter = collections.Counter()
    deltas: collections.Counter = collections.Counter()
    for offset in range(0, len(control), 3):
        control_pixel = control[offset : offset + 3]
        variant_pixel = variant[offset : offset + 3]
        if control_pixel == variant_pixel:
            continue
        colors[tuple(variant_pixel)] += 1
        deltas[
            tuple(int(variant_pixel[channel]) - int(control_pixel[channel]) for channel in range(3))
        ] += 1
    return colors, deltas


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-late-depth-reassert.txt",
        "control": evidence_dir / "cloud-late-depth-control.ppm",
        "variant": evidence_dir / "cloud-late-depth-reasserted.ppm",
        "raster": evidence_dir / "cloud-raster-candidates.txt",
        "native": evidence_dir / "sky-native-submission.txt",
    }
    for path in (*paths.values(), BACKEND_SOURCE, PRIOR_WP1007, PRIOR_WP1014):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    prior_wp1007 = json.loads(PRIOR_WP1007.read_text(encoding="utf-8"))
    prior_wp1014 = json.loads(PRIOR_WP1014.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    results = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    raster_draws = common.records(paths["raster"].read_text(encoding="utf-8"), RASTER_PREFIX)
    native_draws = common.records(paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX)
    result = results[0] if len(results) == 1 else {}
    raster = raster_draws[0] if len(raster_draws) == 1 else {}

    width, height, control = common.read_ppm(paths["control"])
    variant_width, variant_height, variant = common.read_ppm(paths["variant"])
    control_hash = common.fnv1a64(control)
    variant_hash = common.fnv1a64(variant)
    delta = common.pixel_delta(control, variant, width, height)
    colors, deltas = changed_palette(control, variant)
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1015"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_late_depth_reassert_expected_pass") == 2
        and stage.get("cloud_late_depth_reassert_same_submit") is True
        and stage.get("cloud_late_depth_reassert_changed_commands")
            == ["depth_test_enable", "depth_func_lequal"]
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1015-cloud-late-depth-reassert.enabled" in sentinels
        and not {
            "wp1008-cloud-depth-disabled-ab.enabled",
            "wp1013-cloud-depth-compare-atlas.enabled",
            "wp1014-cloud-fragment-depth-blend-atlas.enabled",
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
    checks["same_packet_only_late_depth_commands_change"] = (
        common.integer(result, "same_packet") == 1
        and common.integer(result, "geometry") > 0
        and common.integer(result, "texture") > 0
        and common.integer(result, "vertices") == 65
        and common.integer(result, "indices") == 336
        and result.get("control_depth_enabled") == "1"
        and result.get("control_depth_func") == "lequal"
        and result.get("control_depth_order") == "before_fragment_and_texture"
        and result.get("variant_depth_enabled") == "1"
        and result.get("variant_depth_func") == "lequal"
        and result.get("variant_depth_order") == "after_fragment_and_texture"
        and result.get("changed_commands") == "depth_test_enable_and_depth_func_only"
    )
    checks["all_other_production_state_is_exact"] = (
        result.get("depth_write") == "disabled"
        and result.get("cull") == "back"
        and result.get("scissor") == "source"
        and result.get("fragment_program") == "sky"
        and result.get("texture_binding") == "source"
        and result.get("blend") == "source_alpha_one_minus_source_alpha"
    )
    checks["both_full_frame_readbacks_and_hashes_exact"] = (
        common.integer(result, "control_captured") == 1
        and common.integer(result, "reasserted_captured") == 1
        and width == variant_width == common.integer(result, "width") == 1280
        and height == variant_height == common.integer(result, "height") == 720
        and int(result["control_hash"], 16) == control_hash
        and int(result["reasserted_hash"], 16) == variant_hash
    )
    checks["late_reassert_pixel_delta_exact"] = (
        delta["changed_pixels"] == 5346
        and delta["total_pixels"] == 921600
        and delta["difference_bounds"] == [0, 0, 1279, 46]
        and delta["maximum_channel_delta"] == 1
    )
    checks["uniform_alpha_blend_delta_exact"] = (
        len(colors) == 47
        and deltas == collections.Counter({(0, -1, -1): 5346})
    )
    checks["prior_cull_only_control_rules_out_plain_redraw"] = (
        prior_wp1007.get("passed") is True
        and prior_wp1007.get("classification")
            == "same_submit_cull_disable_changes_zero_full_frame_pixels"
        and prior_wp1007.get("pixel_comparison", {}).get("changed_pixels") == 0
    )
    checks["prior_fragment_depth_blend_atlas_localizes_order"] = (
        prior_wp1014.get("passed") is True
        and prior_wp1014.get("classification")
            == "late_depth_state_reassertion_activates_production_cloud_fragment_output"
        and prior_wp1014.get("late_depth_state_ordering_is_remaining_boundary") is True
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
    checks["release_disabled_exact_reassert_boundary"] = (
        "wp1015-cloud-late-depth-reassert.enabled" in backend
        and "rsxSetDepthTestEnable(mContext, GCM_TRUE);\n            rsxSetDepthFunc(mContext, GCM_LEQUAL);\n            drawSky();"
            in backend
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
        "work_package": "WP-1015",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "late_depth_enable_lequal_reassert_only_activates_production_cloud_pixels",
        "evidence": str(evidence_dir),
        "pixel_comparison": delta,
        "changed_palette": {
            "unique_variant_colors": len(colors),
            "unique_deltas": len(deltas),
            "exact_delta": [0, -1, -1],
            "exact_delta_pixels": deltas.get((0, -1, -1), 0),
        },
        "production_repair_candidate": "reassert_depth_test_enable_and_lequal_immediately_before_draw",
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "reasserted_ppm_sha256": common.sha256_file(paths["variant"]),
        "production_behavior_changed": False,
        "correct_cloud_pixels_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": "adopt_late_depth_state_reassertion_and_validate_ordinary_cloud",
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
