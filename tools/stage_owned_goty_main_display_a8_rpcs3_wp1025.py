#!/usr/bin/env python3
"""Stage matched owner-only WP1025 ordinary X8/A8 main-display runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_cloud_contract_rpcs3_wp1003 as stage_wp1003
import stage_owned_goty_cloud_raster_candidates_rpcs3_wp1004 as stage_wp1004
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1025-main-display-a8-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "f75e53e6ad1748f9f1eb9a50746fca63c531da9f94a4ea12c9badb5bc5ff60ef"
LINKED_ELF_SHA256 = "3fa3ee200c0d8827a25fc9f01f1bce7f49a3a9c611d646a4df3f212742d7f6db"
DEFAULT_OUTPUT_ROOTS = {
    "x8": ROOT / "artifacts/diagnostics/wp1025-owned-goty-main-display-x8-rpcs3-v1",
    "a8": ROOT / "artifacts/diagnostics/wp1025-owned-goty-main-display-a8-rpcs3-v1",
}
MAIN_DISPLAY_A8_SENTINEL = Path("USRDIR/openmw/wp1025-main-display-a8.enabled")


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    surface_mode: str,
    force: bool,
) -> dict[str, object]:
    if surface_mode not in DEFAULT_OUTPUT_ROOTS:
        raise ValueError(f"unsupported WP1025 surface mode: {surface_mode}")
    additional_sentinels = {
        stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1025 retains accepted terrain blend layer ordinal two.\n",
        stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1025 retains accepted terrain blend layer ordinal three.\n",
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1025 retains the accepted sky and terrain route census.\n",
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1025 retains exact live sky leaf tracing.\n",
        stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1025 retains successful native sky submission tracing.\n",
        stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1025 retains the accepted cloud input and clip trace.\n",
        stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1025 retains cloud raster-candidate tracing.\n",
    }
    if surface_mode == "a8":
        additional_sentinels[MAIN_DISPLAY_A8_SENTINEL] = (
            b"WP-1025 selects A8R8G8B8 for ordinary main-display surfaces only.\n"
        )
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1025",
        config_marker=f"# WP-1025 ordinary main-display {surface_mode.upper()} run.",
        config_title=f"OpenMW PS3 WP-1025 ordinary main-display {surface_mode.upper()}",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1024 exact A8 production cloud blend",
        source_checkpoint="c7c2efd+WP1025-main-display-a8",
        accepted_baseline_evidence="reports/runtime/wp1024-cloud-a8-rebind-rpcs3-0001",
        result_purpose=(
            "compare matched ordinary main-display X8 and A8 exterior frames "
            "without an injected cloud draw, clear, or submission readback"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "sky_native_program_expected": "sky",
            "sky_native_submissions_required": True,
            "cloud_contract_expected_pass": 2,
            "cloud_contract_one_shot": True,
            "cloud_raster_candidates_expected_pass": 2,
            "cloud_raster_candidates_one_shot": True,
            "late_cloud_depth_production_repair": True,
            "main_display_surface_mode": surface_mode,
            "main_display_surface_format": (
                "a8r8g8b8" if surface_mode == "a8" else "x8r8g8b8"
            ),
            "main_display_a8_candidate_enabled": surface_mode == "a8",
            "main_display_only": True,
            "ordinary_cloud_submission": True,
            "diagnostic_cloud_draw": False,
            "diagnostic_cloud_clear": False,
            "diagnostic_cloud_submission_readback": False,
            "diagnostic_draw_or_shader_sentinel_present": False,
            "production_behavior_changed": False,
            "diagnostic_behavior": "release_disabled_main_display_surface_format_ab",
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files=additional_sentinels,
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1025":
        raise AssertionError("WP-1025 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1025 required ordinary tracing sentinels are missing")
    has_a8_sentinel = MAIN_DISPLAY_A8_SENTINEL.name in sentinels
    if has_a8_sentinel != (surface_mode == "a8"):
        raise AssertionError("WP-1025 main-display surface sentinel drifted")
    prohibited = {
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
        "wp1017-cloud-passive-contribution.enabled",
        "wp1019-cloud-fragment-inputs.enabled",
        "wp1020-cloud-final-output.enabled",
        "wp1021-cloud-late-blend-reassert.enabled",
        "wp1022-cloud-production-alpha.enabled",
        "wp1023-cloud-a8-blend.enabled",
        "wp1024-cloud-a8-rebind.enabled",
        "wp981-perspective-worldlit-census.enabled",
        "wp982-post-door-mixed-w-guard.enabled",
        "wp983-post-door-all-negative-w-guard.enabled",
        "wp984-matrix-convention-anchor.enabled",
        "wp985-contribution-atlas.enabled",
        "wp986-identity-overlay.enabled",
        "wp987-dominant-shape-control.enabled",
        "wp987-dominant-shape-suppression.enabled",
        "wp990-vertical-placement-trace.enabled",
        "wp992-collision-query-trace.enabled",
        "wp993-compound-child-trace.enabled",
        "wp995-sky-bin-override.enabled",
        "wp996-sky-lifecycle.enabled",
        "wp997-render-bin-invocations.enabled",
        "wp998-sky-rejections.enabled",
    }
    if prohibited.intersection(sentinels):
        raise AssertionError("WP-1025 inherited an unrelated rendering diagnostic")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--surface-mode", choices=tuple(DEFAULT_OUTPUT_ROOTS), required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or DEFAULT_OUTPUT_ROOTS[args.surface_mode]
    result = build_stage(
        args.source_stage,
        args.eboot,
        output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.surface_mode,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
