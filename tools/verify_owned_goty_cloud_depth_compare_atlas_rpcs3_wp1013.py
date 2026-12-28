#!/usr/bin/env python3
"""Verify WP1013 same-submit cloud depth-compare atlas evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "8dcaccb6909d90d485388fcefa9693eadbdf5016be28607577a35b04c3825d2a"
EXPECTED_LINKED_ELF_SHA256 = "460ad3fd2ba9865665a39f2835307129d1d5a0d4114392008a5f45644f475a1b"
CONFIG_PREFIX = "OPENMW_PS3_WP1013_CLOUD_DEPTH_COMPARE_ATLAS "
RESULT_PREFIX = "OPENMW_PS3_WP1013_CLOUD_DEPTH_COMPARE_ATLAS_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
BANDS = (
    ("never", 0, 183),
    ("less", 183, 183),
    ("equal", 366, 183),
    ("lequal", 549, 183),
    ("greater", 732, 183),
    ("gequal", 915, 183),
    ("always", 1098, 182),
)
EXPECTED_BANDS = (
    "never:0:183,less:183:183,equal:366:183,lequal:549:183,"
    "greater:732:183,gequal:915:183,always:1098:182"
)
EXPECTED_COUNTS = {
    "never": 0,
    "less": 55160,
    "equal": 0,
    "lequal": 56052,
    "greater": 0,
    "gequal": 0,
    "always": 53779,
}
EXPECTED_BOUNDS = {
    "never": None,
    "less": [183, 0, 365, 302],
    "equal": None,
    "lequal": [549, 0, 731, 306],
    "greater": None,
    "gequal": None,
    "always": [1098, 0, 1279, 297],
}


def band_measurements(control: bytes, atlas: bytes, width: int) -> dict[str, object]:
    measurements: dict[str, object] = {}
    magenta = b"\xff\x00\xff"
    for name, band_x, band_width in BANDS:
        changed = 0
        new_exact_magenta = 0
        control_exact_magenta = 0
        minimum_x = width
        minimum_y = 720
        maximum_x = -1
        maximum_y = -1
        for y in range(720):
            for x in range(band_x, band_x + band_width):
                offset = (y * width + x) * 3
                control_pixel = control[offset : offset + 3]
                atlas_pixel = atlas[offset : offset + 3]
                if control_pixel != atlas_pixel:
                    changed += 1
                    minimum_x = min(minimum_x, x)
                    minimum_y = min(minimum_y, y)
                    maximum_x = max(maximum_x, x)
                    maximum_y = max(maximum_y, y)
                    if atlas_pixel == magenta:
                        new_exact_magenta += 1
                if control_pixel == magenta:
                    control_exact_magenta += 1
        measurements[name] = {
            "x": band_x,
            "width": band_width,
            "changed_pixels": changed,
            "new_exact_magenta_pixels": new_exact_magenta,
            "control_exact_magenta_pixels": control_exact_magenta,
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
        "marker": evidence_dir / "cloud-depth-compare-atlas.txt",
        "control": evidence_dir / "cloud-depth-compare-control.ppm",
        "atlas": evidence_dir / "cloud-depth-compare-atlas.ppm",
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

    width, height, control = common.read_ppm(paths["control"])
    atlas_width, atlas_height, atlas = common.read_ppm(paths["atlas"])
    control_hash = common.fnv1a64(control)
    atlas_hash = common.fnv1a64(atlas)
    delta = common.pixel_delta(control, atlas, width, height)
    bands = band_measurements(control, atlas, width)
    sentinels = set(stage.get("enabled_sentinels", []))

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1013"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_depth_compare_atlas_expected_pass") == 2
        and stage.get("cloud_depth_compare_atlas_same_submit") is True
        and stage.get("cloud_depth_compare_atlas_exact_geometry_mvp") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1013-cloud-depth-compare-atlas.enabled" in sentinels
        and not {
            "wp1008-cloud-depth-disabled-ab.enabled",
            "wp1010-cloud-depth-census.enabled",
            "wp1011-cloud-wpos-depth.enabled",
            "wp1012-cloud-wpos-depth-centered.enabled",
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
        and result.get("depth_surface") == "wp1010_max_clear"
        and result.get("fragment_depth") == "wp1012_strictly_below_one"
        and result.get("depth_test") == "enabled"
        and result.get("depth_write") == "disabled"
        and result.get("cull") == "none"
        and result.get("blend") == "disabled"
        and result.get("fragment_program") == "constant_magenta"
    )
    checks["seven_bands_cover_surface_exactly"] = (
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
    checks["compare_function_pixel_counts_exact"] = all(
        bands[name]["changed_pixels"] == expected
        and bands[name]["new_exact_magenta_pixels"] == expected
        for name, expected in EXPECTED_COUNTS.items()
    )
    checks["compare_function_bounds_exact"] = all(
        bands[name]["difference_bounds"] == expected
        for name, expected in EXPECTED_BOUNDS.items()
    )
    checks["control_contains_no_exact_magenta"] = all(
        band["control_exact_magenta_pixels"] == 0 for band in bands.values()
    )
    checks["less_and_lequal_pass_others_classify_consistently"] = (
        bands["less"]["changed_pixels"] > 0
        and bands["lequal"]["changed_pixels"] > 0
        and bands["always"]["changed_pixels"] > 0
        and all(
            bands[name]["changed_pixels"] == 0
            for name in ("never", "equal", "greater", "gequal")
        )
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
    checks["release_disabled_same_submit_boundary"] = (
        "wp1013-cloud-depth-compare-atlas.enabled" in backend
        and "CompareFunctions" in backend
        and "GCM_NEVER, GCM_LESS, GCM_EQUAL, GCM_LEQUAL" in backend
        and "GCM_GREATER, GCM_GEQUAL, GCM_ALWAYS" in backend
        and "mDiagnosticConstantMagentaFragmentProgram" in backend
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
        "work_package": "WP-1013",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "live_depth_compare_is_correct_and_not_the_cloud_visibility_blocker",
        "evidence": str(evidence_dir),
        "pixel_comparison": delta,
        "bands": bands,
        "passing_functions": ["less", "lequal", "always"],
        "rejecting_functions": ["never", "equal", "greater", "gequal"],
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "atlas_ppm_sha256": common.sha256_file(paths["atlas"]),
        "production_behavior_changed": False,
        "correct_cloud_pixels_claimed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_submit_production_fragment_and_blend_boundary",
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
