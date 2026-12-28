#!/usr/bin/env python3
"""Verify WP1014 cloud production-fragment depth/blend atlas evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "c391d7f17c14ea047e2e7ba7e9fbeb69fbbc2e4637dd3872d8b539d2a289e196"
EXPECTED_LINKED_ELF_SHA256 = "5346ccb894538d6cfcf88cf9c9cc6f524949e5664dfe5c7447f427b71cc92850"
CONFIG_PREFIX = "OPENMW_PS3_WP1014_CLOUD_FRAGMENT_DEPTH_BLEND_ATLAS "
RESULT_PREFIX = "OPENMW_PS3_WP1014_CLOUD_FRAGMENT_DEPTH_BLEND_ATLAS_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
PRIOR_WP1007 = ROOT / "reports/runtime/wp1007-cloud-cull-disabled-ab-rpcs3-0001/cloud-cull-disabled-ab-verification.json"
PRIOR_WP1008 = ROOT / "reports/runtime/wp1008-cloud-depth-disabled-ab-rpcs3-0001/cloud-depth-disabled-ab-verification.json"
PRIOR_WP1013 = ROOT / "reports/runtime/wp1013-cloud-depth-compare-atlas-rpcs3-0001/cloud-depth-compare-atlas-verification.json"
BANDS = (
    ("lequal_blend_on", 0, 320),
    ("lequal_blend_off", 320, 320),
    ("depth_off_blend_on", 640, 320),
    ("depth_off_blend_off", 960, 320),
)
EXPECTED_BANDS = (
    "lequal_blend_on:0:320,lequal_blend_off:320:320,"
    "depth_off_blend_on:640:320,depth_off_blend_off:960:320"
)
EXPECTED_COUNTS = {
    "lequal_blend_on": 58079,
    "lequal_blend_off": 97603,
    "depth_off_blend_on": 69421,
    "depth_off_blend_off": 95239,
}
EXPECTED_BOUNDS = {
    "lequal_blend_on": [0, 0, 319, 277],
    "lequal_blend_off": [320, 0, 639, 306],
    "depth_off_blend_on": [640, 0, 959, 278],
    "depth_off_blend_off": [960, 0, 1279, 302],
}


def band_measurements(control: bytes, atlas: bytes, width: int) -> dict[str, object]:
    measurements: dict[str, object] = {}
    for name, band_x, band_width in BANDS:
        changed = 0
        colors: set[tuple[int, int, int]] = set()
        minimum_color = [255, 255, 255]
        maximum_color = [0, 0, 0]
        minimum_x = width
        minimum_y = 720
        maximum_x = -1
        maximum_y = -1
        for y in range(720):
            for x in range(band_x, band_x + band_width):
                offset = (y * width + x) * 3
                control_pixel = control[offset : offset + 3]
                atlas_pixel = atlas[offset : offset + 3]
                if control_pixel == atlas_pixel:
                    continue
                changed += 1
                color = tuple(atlas_pixel)
                colors.add(color)
                for channel in range(3):
                    minimum_color[channel] = min(minimum_color[channel], color[channel])
                    maximum_color[channel] = max(maximum_color[channel], color[channel])
                minimum_x = min(minimum_x, x)
                minimum_y = min(minimum_y, y)
                maximum_x = max(maximum_x, x)
                maximum_y = max(maximum_y, y)
        measurements[name] = {
            "x": band_x,
            "width": band_width,
            "changed_pixels": changed,
            "unique_atlas_colors": len(colors),
            "atlas_channel_minimum": minimum_color if changed else None,
            "atlas_channel_maximum": maximum_color if changed else None,
            "difference_bounds": (
                [minimum_x, minimum_y, maximum_x, maximum_y]
                if changed
                else None
            ),
        }
    return measurements


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-fragment-depth-blend-atlas.txt",
        "control": evidence_dir / "cloud-fragment-depth-blend-control.ppm",
        "atlas": evidence_dir / "cloud-fragment-depth-blend-atlas.ppm",
        "raster": evidence_dir / "cloud-raster-candidates.txt",
        "native": evidence_dir / "sky-native-submission.txt",
    }
    for path in (
        *paths.values(),
        BACKEND_SOURCE,
        PRIOR_WP1007,
        PRIOR_WP1008,
        PRIOR_WP1013,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    prior_wp1007 = json.loads(PRIOR_WP1007.read_text(encoding="utf-8"))
    prior_wp1008 = json.loads(PRIOR_WP1008.read_text(encoding="utf-8"))
    prior_wp1013 = json.loads(PRIOR_WP1013.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    results = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    raster_draws = common.records(paths["raster"].read_text(encoding="utf-8"), RASTER_PREFIX)
    native_draws = common.records(paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX)
    result = results[0] if len(results) == 1 else {}
    raster = raster_draws[0] if len(raster_draws) == 1 else {}

    width, height, control = common.read_ppm(paths["control"])
    atlas_width, atlas_height, atlas = common.read_ppm(paths["atlas"])
    control_hash = common.fnv1a64(control)
    atlas_hash = common.fnv1a64(atlas)
    delta = common.pixel_delta(control, atlas, width, height)
    bands = band_measurements(control, atlas, width)
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1014"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_fragment_depth_blend_atlas_expected_pass") == 2
        and stage.get("cloud_fragment_depth_blend_atlas_same_submit") is True
        and stage.get("cloud_fragment_depth_blend_atlas_fragment_program") == "sky"
        and stage.get("cloud_fragment_depth_blend_atlas_texture_binding") == "source"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1014-cloud-fragment-depth-blend-atlas.enabled" in sentinels
        and not {
            "wp1008-cloud-depth-disabled-ab.enabled",
            "wp1010-cloud-depth-census.enabled",
            "wp1011-cloud-wpos-depth.enabled",
            "wp1012-cloud-wpos-depth-centered.enabled",
            "wp1013-cloud-depth-compare-atlas.enabled",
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
    checks["same_packet_exact_production_fragment_state"] = (
        common.integer(result, "same_packet") == 1
        and common.integer(result, "geometry") > 0
        and common.integer(result, "texture") > 0
        and common.integer(result, "vertices") == 65
        and common.integer(result, "indices") == 336
        and result.get("depth_surface") == "wp1010_max_clear"
        and result.get("fragment_depth") == "wp1012_strictly_below_one"
        and result.get("depth_write") == "disabled"
        and result.get("cull") == "none"
        and result.get("fragment_program") == "sky"
        and result.get("texture_binding") == "source"
        and result.get("blend_function") == "src_alpha_one_minus_src_alpha"
    )
    checks["four_bands_cover_surface_exactly"] = (
        result.get("bands") == EXPECTED_BANDS
        and BANDS[0][1] == 0
        and sum(band_width for _, _, band_width in BANDS) == 1280
        and all(
            BANDS[index][1] + BANDS[index][2] == BANDS[index + 1][1]
            for index in range(len(BANDS) - 1)
        )
    )
    checks["both_full_frame_readbacks_and_hashes_exact"] = (
        common.integer(result, "control_captured") == 1
        and common.integer(result, "atlas_captured") == 1
        and width == atlas_width == common.integer(result, "width") == 1280
        and height == atlas_height == common.integer(result, "height") == 720
        and int(result["control_hash"], 16) == control_hash
        and int(result["atlas_hash"], 16) == atlas_hash
    )
    checks["condition_pixel_counts_exact"] = all(
        bands[name]["changed_pixels"] == expected
        for name, expected in EXPECTED_COUNTS.items()
    )
    checks["condition_bounds_exact"] = all(
        bands[name]["difference_bounds"] == expected
        for name, expected in EXPECTED_BOUNDS.items()
    )
    checks["all_conditions_produce_nontrivial_color"] = all(
        band["changed_pixels"] > 50000 and band["unique_atlas_colors"] > 1000
        for band in bands.values()
    )
    checks["alpha_blend_changes_output_but_does_not_hide_it"] = (
        bands["lequal_blend_on"]["changed_pixels"] > 0
        and bands["depth_off_blend_on"]["changed_pixels"] > 0
        and bands["lequal_blend_off"]["changed_pixels"]
            > bands["lequal_blend_on"]["changed_pixels"]
        and bands["depth_off_blend_off"]["changed_pixels"]
            > bands["depth_off_blend_on"]["changed_pixels"]
    )
    checks["prior_cull_only_redraw_was_zero"] = (
        prior_wp1007.get("passed") is True
        and prior_wp1007.get("classification")
            == "same_submit_cull_disable_changes_zero_full_frame_pixels"
        and prior_wp1007.get("pixel_comparison", {}).get("changed_pixels") == 0
    )
    checks["prior_late_depth_disable_activated_production_pixels"] = (
        prior_wp1008.get("passed") is True
        and prior_wp1008.get("classification")
            == "same_submit_depth_disable_changes_full_frame_cloud_pixels"
        and prior_wp1008.get("pixel_comparison", {}).get("changed_pixels") == 306280
    )
    checks["prior_compare_lattice_is_correct"] = (
        prior_wp1013.get("passed") is True
        and prior_wp1013.get("classification")
            == "live_depth_compare_is_correct_and_not_the_cloud_visibility_blocker"
        and prior_wp1013.get("passing_functions") == ["less", "lequal", "always"]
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
    checks["release_disabled_late_depth_state_boundary"] = (
        "wp1014-cloud-fragment-depth-blend-atlas.enabled" in backend
        and "DepthBlendCondition" in backend
        and "mSkyFragmentProgram" in backend
        and "rsxSetDepthFunc(mContext, GCM_LEQUAL);" in backend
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
        "work_package": "WP-1014",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "late_depth_state_reassertion_activates_production_cloud_fragment_output",
        "evidence": str(evidence_dir),
        "pixel_comparison": delta,
        "bands": bands,
        "fragment_program_works": True,
        "source_texture_binding_works": True,
        "alpha_blend_output_nonzero": True,
        "depth_compare_math_correct": True,
        "late_depth_state_ordering_is_remaining_boundary": True,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "atlas_ppm_sha256": common.sha256_file(paths["atlas"]),
        "production_behavior_changed": False,
        "correct_cloud_pixels_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_submit_late_depth_enable_lequal_reassert_ab",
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
