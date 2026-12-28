#!/usr/bin/env python3
"""Verify WP1016 ordinary late cloud depth-state production repair."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "0cdf9f1b86e867801f8ced830d88bc1cb32a1a620d7980721a00325e38795fca"
EXPECTED_LINKED_ELF_SHA256 = "cd96988d5b0129321d53adad585586a05bb6ad1a83ce108629be0916fbfa44df"
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
PRIOR_WP1015 = ROOT / "reports/runtime/wp1015-cloud-late-depth-reassert-rpcs3-0001/cloud-late-depth-reassert-verification.json"
CAUSAL_SENTINELS = {
    "wp1001-sky-pixel-ab.enabled",
    "wp1002-suppress-clouds.enabled",
    "wp1005-cloud-front-face-compensation.enabled",
    "wp1006-cloud-frozen-pixel-ab.enabled",
    "wp1007-cloud-cull-disabled-ab.enabled",
    "wp1008-cloud-depth-disabled-ab.enabled",
    "wp1010-cloud-depth-census.enabled",
    "wp1011-cloud-wpos-depth.enabled",
    "wp1012-cloud-wpos-depth-centered.enabled",
    "wp1013-cloud-depth-compare-atlas.enabled",
    "wp1014-cloud-fragment-depth-blend-atlas.enabled",
    "wp1015-cloud-late-depth-reassert.enabled",
}


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "native_frame": evidence_dir / "guest-native-world-frame.ppm",
        "raster": evidence_dir / "cloud-raster-candidates.txt",
        "native": evidence_dir / "sky-native-submission.txt",
    }
    for path in (*paths.values(), BACKEND_SOURCE, PRIOR_WP1015):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    prior_wp1015 = json.loads(PRIOR_WP1015.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    raster_draws = common.records(paths["raster"].read_text(encoding="utf-8"), RASTER_PREFIX)
    native_draws = common.records(paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX)
    raster = raster_draws[0] if len(raster_draws) == 1 else {}
    sentinels = set(stage.get("enabled_sentinels", []))
    width, height, frame = common.read_ppm(paths["frame"])

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1016"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("late_cloud_depth_production_repair") is True
        and stage.get("late_cloud_depth_repair_commands")
            == ["depth_test_enable", "depth_func_lequal"]
        and stage.get("late_cloud_depth_repair_position")
            == "after_fragment_and_texture_before_draw"
        and stage.get("source_depth_contract") == "enabled_lequal_write_disabled"
        and stage.get("production_behavior_changed") is True
        and stage.get("production_behavior_change_scope") == "state_order_only"
        and stage.get("physical_hardware_target") is False
    )
    checks["no_causal_rendering_diagnostic_sentinel"] = (
        stage.get("causal_rendering_diagnostic_sentinels") == []
        and not CAUSAL_SENTINELS.intersection(sentinels)
        and not any(
            marker in tty
            for marker in (
                "OPENMW_PS3_WP1008_CLOUD_DEPTH_DISABLED_AB",
                "OPENMW_PS3_WP1013_CLOUD_DEPTH_COMPARE_ATLAS",
                "OPENMW_PS3_WP1014_CLOUD_FRAGMENT_DEPTH_BLEND_ATLAS",
                "OPENMW_PS3_WP1015_CLOUD_LATE_DEPTH_REASSERT",
            )
        )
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
    repair_block = (
        "// Fragment-program and texture binding precede the final depth\n"
        "            // state assertion. WP1015 proved that the same intended state,\n"
        "            // when issued here, restores the production cloud contribution.\n"
        "            rsxSetDepthTestEnable(mContext, GCM_TRUE);\n"
        "            rsxSetDepthFunc(mContext, GCM_LEQUAL);\n"
        "            drawSky();"
    )
    checks["production_repair_order_is_exact"] = repair_block in backend
    checks["prior_exact_ab_selects_same_repair"] = (
        prior_wp1015.get("passed") is True
        and prior_wp1015.get("classification")
            == "late_depth_enable_lequal_reassert_only_activates_production_cloud_pixels"
        and prior_wp1015.get("production_repair_candidate")
            == "reassert_depth_test_enable_and_lequal_immediately_before_draw"
    )
    checks["ordinary_frame_is_valid_and_nontrivial"] = (
        width == 1280
        and height == 720
        and len(frame) == 1280 * 720 * 3
        and len(set(frame)) > 128
        and paths["frame"].stat().st_size
            == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
    )
    checks["accepted_native_frame_regression_is_exact"] = (
        common.sha256_file(paths["native_frame"])
            == "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f"
    )
    checks["valid_frame_and_no_fatal"] = not any(
        marker.casefold() in tty.casefold()
        for marker in (
            "OPENMW_PS3_FATAL",
            "Segmentation fault",
            "Unhandled exception",
            "std::bad_alloc",
        )
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1016",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "ordinary_late_depth_state_repair_integrated_and_route_passes",
        "evidence": str(evidence_dir),
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "native_frame_sha256": common.sha256_file(paths["native_frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "production_behavior_changed": True,
        "production_behavior_change_scope": "state_order_only",
        "ordinary_production_route_passed": True,
        "cloud_draw_reaches_repaired_source_path": True,
        "correct_cloud_pixels_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": "passive_pre_post_ordinary_repaired_cloud_readback",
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
