#!/usr/bin/env python3
"""Verify WP1007 same-submit back-cull versus cull-disabled cloud pixels."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as wp1006


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "7dd6547445bc9121e453ea2aba2eda6f86d7cfa48a5b91c543012f8474d63766"
EXPECTED_LINKED_ELF_SHA256 = "b99cf3a3356a0ee7b0fd0171fbbd90b13aaaa47d7fe54eed37d156a899b34f0a"
CONFIG_PREFIX = "OPENMW_PS3_WP1007_CLOUD_CULL_DISABLED_AB "
RESULT_PREFIX = "OPENMW_PS3_WP1007_CLOUD_CULL_DISABLED_AB_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    marker_path = evidence_dir / "cloud-cull-disabled-ab.txt"
    control_path = evidence_dir / "cloud-cull-control.ppm"
    variant_path = evidence_dir / "cloud-cull-disabled.ppm"
    raster_path = evidence_dir / "cloud-raster-candidates.txt"
    native_path = evidence_dir / "sky-native-submission.txt"
    for path in (
        result_path,
        tty_path,
        frame_path,
        marker_path,
        control_path,
        variant_path,
        raster_path,
        native_path,
        BACKEND_SOURCE,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    marker_text = marker_path.read_text(encoding="utf-8")
    raster_text = raster_path.read_text(encoding="utf-8")
    native_text = native_path.read_text(encoding="utf-8")
    configs = wp1006.records(tty, CONFIG_PREFIX)
    results = wp1006.records(marker_text, RESULT_PREFIX)
    raster_draws = wp1006.records(raster_text, RASTER_PREFIX)
    native_draws = wp1006.records(native_text, NATIVE_DRAW_PREFIX)
    result = results[0] if len(results) == 1 else {}
    raster = raster_draws[0] if len(raster_draws) == 1 else {}

    control_width, control_height, control = wp1006.read_ppm(control_path)
    variant_width, variant_height, variant = wp1006.read_ppm(variant_path)
    control_hash = wp1006.fnv1a64(control)
    variant_hash = wp1006.fnv1a64(variant)
    delta = wp1006.pixel_delta(
        control, variant, control_width, control_height
    )
    changed_pixels = int(delta["changed_pixels"])
    delta_observed = changed_pixels > 0

    sentinels = set(stage.get("enabled_sentinels", []))
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1007"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_cull_disabled_ab_expected_pass") == 2
        and stage.get("cloud_cull_disabled_ab_same_submit") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1004-cloud-raster-candidates.enabled" in sentinels
        and "wp1007-cloud-cull-disabled-ab.enabled" in sentinels
        and "wp1006-cloud-frozen-pixel-ab.enabled" not in sentinels
        and "wp1005-cloud-front-face-compensation.enabled" not in sentinels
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
        and wp1006.integer(configs[0], "enabled") == 1
        and len(results) == 1
    )
    checks["same_packet_cull_enable_pair"] = (
        wp1006.integer(result, "same_packet") == 1
        and wp1006.integer(result, "source_front_winding") == 0
        and wp1006.integer(result, "cull_mode") == 2
        and wp1006.integer(result, "control_cull_enabled") == 1
        and wp1006.integer(result, "variant_cull_enabled") == 0
        and wp1006.integer(result, "geometry") > 0
        and wp1006.integer(result, "texture") > 0
    )
    checks["both_full_frame_readbacks_captured"] = (
        wp1006.integer(result, "control_captured") == 1
        and wp1006.integer(result, "variant_captured") == 1
        and control_width == variant_width == wp1006.integer(result, "width") == 1280
        and control_height == variant_height == wp1006.integer(result, "height") == 720
    )
    checks["runtime_hashes_match_exact_ppm_payloads"] = (
        int(result["control_hash"], 16) == control_hash
        and int(result["variant_hash"], 16) == variant_hash
    )
    checks["pixel_delta_and_hash_classification_cohere"] = (
        (delta_observed and control_hash != variant_hash
            and int(delta["maximum_channel_delta"]) > 0
            and delta["difference_bounds"] is not None)
        or (not delta_observed and control_hash == variant_hash
            and int(delta["maximum_channel_delta"]) == 0
            and delta["difference_bounds"] is None)
    )
    checks["back_culled_control_contract_retained"] = (
        len(raster_draws) == 1
        and wp1006.integer(raster, "visible_triangles") == 21
        and wp1006.integer(raster, "culled") == 21
        and wp1006.integer(raster, "raster_candidates") == 0
        and wp1006.integer(raster, "visible_alpha_triangles") == 21
    )
    checks["cloud_reaches_native_backend"] = (
        len(native_draws) == 2
        and [wp1006.integer(record, "sky_pass") for record in native_draws]
            == [0, 2]
        and all(wp1006.integer(record, "submitted") == 1 for record in native_draws)
        and wp1006.integer(native_draws[1], "vertices") == 65
        and wp1006.integer(native_draws[1], "indices") == 336
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_exact_cull_toggle_boundary"] = all(
        marker in backend
        for marker in (
            "wp1007-cloud-cull-disabled-ab.enabled",
            "static const bool wp1007Enabled",
            "Wp1007CloudCullControlImagePath",
            "Wp1007CloudCullDisabledImagePath",
            "control_cull_enabled=1",
            "variant_cull_enabled=0",
            "rsxSetCullFaceEnable(mContext, GCM_FALSE)",
            "rsxSetCullFaceEnable(mContext, GCM_TRUE)",
        )
    )
    checks["valid_frame_and_no_fatal"] = (
        frame_path.stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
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
    classification = (
        "same_submit_cull_disable_changes_full_frame_cloud_pixels"
        if delta_observed
        else "same_submit_cull_disable_changes_zero_full_frame_pixels"
    )
    next_test = (
        "validate_sky_scoped_cull_disable_as_production_cloud_repair"
        if delta_observed
        else "same_submit_cull_disabled_depth_test_ab"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-1007",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": classification,
        "evidence": str(evidence_dir),
        "same_submit_contract": {
            "same_packet": True,
            "geometry_handle": wp1006.integer(result, "geometry"),
            "texture_handle": wp1006.integer(result, "texture"),
            "front_winding": "counter_clockwise",
            "control_cull": "back",
            "variant_cull": "disabled",
            "width": control_width,
            "height": control_height,
            "control_fnv1a64": f"{control_hash:016x}",
            "variant_fnv1a64": f"{variant_hash:016x}",
        },
        "pixel_comparison": delta,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": wp1006.sha256_file(frame_path),
        "tty_sha256": wp1006.sha256_file(tty_path),
        "marker_sha256": wp1006.sha256_file(marker_path),
        "control_ppm_sha256": wp1006.sha256_file(control_path),
        "variant_ppm_sha256": wp1006.sha256_file(variant_path),
        "cull_disable_pixel_effect_observed": delta_observed and passed,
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
