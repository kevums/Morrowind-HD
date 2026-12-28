#!/usr/bin/env python3
"""Verify WP1017 passive ordinary repaired cloud contribution evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "8d47765a265b24b2101d4ce96dc6ae3bd7107330de26400fdbe21b47f6633519"
EXPECTED_LINKED_ELF_SHA256 = "c7feb1ab69822f6fd143a390536c7cae7f1412543b8f802f1256f85282caa86f"
CONFIG_PREFIX = "OPENMW_PS3_WP1017_CLOUD_PASSIVE_CONTRIBUTION "
RESULT_PREFIX = "OPENMW_PS3_WP1017_CLOUD_PASSIVE_CONTRIBUTION_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
PRIOR_WP1015 = ROOT / "reports/runtime/wp1015-cloud-late-depth-reassert-rpcs3-0001/cloud-late-depth-reassert-verification.json"


def changed_palette(pre: bytes, post: bytes) -> tuple[collections.Counter, collections.Counter]:
    colors: collections.Counter = collections.Counter()
    deltas: collections.Counter = collections.Counter()
    for offset in range(0, len(pre), 3):
        pre_pixel = pre[offset : offset + 3]
        post_pixel = post[offset : offset + 3]
        if pre_pixel == post_pixel:
            continue
        colors[tuple(post_pixel)] += 1
        deltas[
            tuple(int(post_pixel[channel]) - int(pre_pixel[channel]) for channel in range(3))
        ] += 1
    return colors, deltas


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-passive-contribution.txt",
        "pre": evidence_dir / "cloud-passive-pre.ppm",
        "post": evidence_dir / "cloud-passive-post.ppm",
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
    configs = common.records(tty, CONFIG_PREFIX)
    results = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    raster_draws = common.records(paths["raster"].read_text(encoding="utf-8"), RASTER_PREFIX)
    native_draws = common.records(paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX)
    result = results[0] if len(results) == 1 else {}
    raster = raster_draws[0] if len(raster_draws) == 1 else {}

    width, height, pre = common.read_ppm(paths["pre"])
    post_width, post_height, post = common.read_ppm(paths["post"])
    pre_hash = common.fnv1a64(pre)
    post_hash = common.fnv1a64(post)
    delta = common.pixel_delta(pre, post, width, height)
    colors, deltas = changed_palette(pre, post)
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1017"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("late_cloud_depth_production_repair") is True
        and stage.get("passive_cloud_contribution_expected_pass") == 2
        and stage.get("passive_cloud_contribution_same_submit") is True
        and stage.get("passive_cloud_contribution_render_state_changed") is False
        and stage.get("passive_cloud_contribution_duplicate_draw") is False
        and stage.get("diagnostic_behavior") == "readback_synchronization_only"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1017-cloud-passive-contribution.enabled" in sentinels
    )
    checks["state_changing_cloud_diagnostics_absent"] = not {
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
    }.intersection(sentinels)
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
    checks["passive_single_production_draw_contract"] = (
        common.integer(result, "ordinary_production_draw") == 1
        and common.integer(result, "render_state_changed") == 0
        and common.integer(result, "duplicate_draw") == 0
        and common.integer(result, "geometry") > 0
        and common.integer(result, "texture") > 0
        and common.integer(result, "vertices") == 65
        and common.integer(result, "indices") == 336
    )
    checks["ordinary_repaired_render_state_exact"] = (
        result.get("depth_enabled") == "1"
        and result.get("depth_func") == "lequal"
        and result.get("depth_write") == "disabled"
        and result.get("cull") == "back"
        and result.get("scissor") == "source"
        and result.get("fragment_program") == "sky"
        and result.get("texture_binding") == "source"
        and result.get("blend") == "source_alpha_one_minus_source_alpha"
    )
    checks["both_full_frame_readbacks_and_hashes_exact"] = (
        common.integer(result, "pre_captured") == 1
        and common.integer(result, "post_captured") == 1
        and width == post_width == common.integer(result, "width") == 1280
        and height == post_height == common.integer(result, "height") == 720
        and int(result["pre_hash"], 16) == pre_hash
        and int(result["post_hash"], 16) == post_hash
    )
    checks["ordinary_cloud_pixel_delta_exact"] = (
        delta["changed_pixels"] == 5346
        and delta["total_pixels"] == 921600
        and delta["difference_bounds"] == [0, 0, 1279, 46]
        and delta["maximum_channel_delta"] == 1
    )
    checks["ordinary_cloud_palette_exact"] = (
        len(colors) == 47
        and deltas == collections.Counter({(0, -1, -1): 5346})
    )
    checks["passive_result_matches_wp1015_repair_ab"] = (
        prior_wp1015.get("passed") is True
        and prior_wp1015.get("pixel_comparison", {}).get("changed_pixels") == 5346
        and prior_wp1015.get("pixel_comparison", {}).get("difference_bounds")
            == [0, 0, 1279, 46]
        and prior_wp1015.get("changed_palette", {}).get("exact_delta") == [0, -1, -1]
        and prior_wp1015.get("changed_palette", {}).get("exact_delta_pixels") == 5346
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
    checks["release_disabled_readback_only_boundary"] = (
        "wp1017-cloud-passive-contribution.enabled" in backend
        and "render_state_changed=0 duplicate_draw=0" in backend
        and "preCaptured = captureWpCloudFrozenFrame" in backend
        and "const bool postCaptured = captureWpCloudFrozenFrame" in backend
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
        "work_package": "WP-1017",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "single_ordinary_repaired_cloud_draw_contributes_exact_framebuffer_pixels",
        "evidence": str(evidence_dir),
        "pixel_comparison": delta,
        "changed_palette": {
            "unique_post_colors": len(colors),
            "unique_deltas": len(deltas),
            "exact_delta": [0, -1, -1],
            "exact_delta_pixels": deltas.get((0, -1, -1), 0),
        },
        "ordinary_cloud_framebuffer_contribution_proved": True,
        "visual_cloud_correctness_claimed": False,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "pre_ppm_sha256": common.sha256_file(paths["pre"]),
        "post_ppm_sha256": common.sha256_file(paths["post"]),
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "cloud_texture_alpha_and_visual_contrast_contract",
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
