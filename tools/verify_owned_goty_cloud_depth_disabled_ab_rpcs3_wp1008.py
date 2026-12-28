#!/usr/bin/env python3
"""Verify WP1008 same-submit cloud depth-test enabled/disabled pixels."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "8e6e04fea0c637453357ebd4382107242bf2ad31f3990958f18e44473b22f81f"
EXPECTED_LINKED_ELF_SHA256 = "e5a1aee75c3cc7c3067b5eae2792f7b0e8998d6785edcf85de1f224a32b86c44"
CONFIG_PREFIX = "OPENMW_PS3_WP1008_CLOUD_DEPTH_DISABLED_AB "
RESULT_PREFIX = "OPENMW_PS3_WP1008_CLOUD_DEPTH_DISABLED_AB_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-depth-disabled-ab.txt",
        "control": evidence_dir / "cloud-depth-control.ppm",
        "variant": evidence_dir / "cloud-depth-disabled.ppm",
        "raster": evidence_dir / "cloud-raster-candidates.txt",
        "native": evidence_dir / "sky-native-submission.txt",
    }
    for path in (*paths.values(), BACKEND_SOURCE):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(paths["result"].read_text(encoding="utf-8"))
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
    delta_observed = int(delta["changed_pixels"]) > 0
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1008"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_depth_disabled_ab_expected_pass") == 2
        and stage.get("cloud_depth_disabled_ab_same_submit") is True
        and stage.get("cloud_depth_disabled_ab_both_cull_enabled") is False
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1008-cloud-depth-disabled-ab.enabled" in sentinels
        and "wp1007-cloud-cull-disabled-ab.enabled" not in sentinels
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
        len(configs) == 1 and common.integer(configs[0], "enabled") == 1 and len(results) == 1
    )
    checks["same_packet_depth_enable_pair"] = (
        common.integer(result, "same_packet") == 1
        and common.integer(result, "source_front_winding") == 0
        and common.integer(result, "cull_mode") == 2
        and common.integer(result, "control_cull_enabled") == 0
        and common.integer(result, "variant_cull_enabled") == 0
        and common.integer(result, "control_depth_enabled") == 1
        and common.integer(result, "variant_depth_enabled") == 0
        and common.integer(result, "geometry") > 0
        and common.integer(result, "texture") > 0
    )
    checks["both_full_frame_readbacks_captured"] = (
        common.integer(result, "control_captured") == 1
        and common.integer(result, "variant_captured") == 1
        and width == variant_width == common.integer(result, "width") == 1280
        and height == variant_height == common.integer(result, "height") == 720
    )
    checks["runtime_hashes_match_exact_ppm_payloads"] = (
        int(result["control_hash"], 16) == control_hash
        and int(result["variant_hash"], 16) == variant_hash
    )
    checks["pixel_delta_and_hash_classification_cohere"] = (
        (delta_observed and control_hash != variant_hash and int(delta["maximum_channel_delta"]) > 0 and delta["difference_bounds"] is not None)
        or (not delta_observed and control_hash == variant_hash and int(delta["maximum_channel_delta"]) == 0 and delta["difference_bounds"] is None)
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
    checks["release_disabled_exact_depth_toggle_boundary"] = all(
        marker in backend
        for marker in (
            "wp1008-cloud-depth-disabled-ab.enabled",
            "static const bool wp1008Enabled",
            "control_depth_enabled=1",
            "variant_depth_enabled=0",
            "Wp1008CloudDepthControlImagePath",
            "Wp1008CloudDepthDisabledImagePath",
            "rsxSetDepthTestEnable(mContext, GCM_FALSE)",
            "rsxSetDepthTestEnable(mContext, GCM_TRUE)",
        )
    )
    checks["valid_frame_and_no_fatal"] = (
        paths["frame"].stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(marker.casefold() in tty.casefold() for marker in ("OPENMW_PS3_FATAL", "Segmentation fault", "Unhandled exception", "std::bad_alloc"))
    )

    passed = all(checks.values())
    classification = (
        "same_submit_depth_disable_changes_full_frame_cloud_pixels"
        if delta_observed
        else "same_submit_depth_disable_changes_zero_full_frame_pixels"
    )
    next_test = (
        "validate_sky_depth_state_against_source_contract"
        if delta_observed
        else "same_submit_forced_fragment_output_ab"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-1008",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": classification,
        "evidence": str(evidence_dir),
        "same_submit_contract": {
            "same_packet": True,
            "geometry_handle": common.integer(result, "geometry"),
            "texture_handle": common.integer(result, "texture"),
            "front_winding": "counter_clockwise",
            "culling": "disabled_for_both",
            "control_depth": "enabled_lequal",
            "variant_depth": "disabled",
            "width": width,
            "height": height,
            "control_fnv1a64": f"{control_hash:016x}",
            "variant_fnv1a64": f"{variant_hash:016x}",
        },
        "pixel_comparison": delta,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "variant_ppm_sha256": common.sha256_file(paths["variant"]),
        "depth_disable_pixel_effect_observed": delta_observed and passed,
        "cloud_pass_framebuffer_contribution_proved": delta_observed and passed,
        "correct_cloud_pixels_claimed": False,
        "correct_sky_rendering_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "production_behavior_changed": False,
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
