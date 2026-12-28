#!/usr/bin/env python3
"""Stage the owner-only WP1013 same-submit cloud depth-compare atlas."""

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
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1013-cloud-depth-compare-atlas-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "8dcaccb6909d90d485388fcefa9693eadbdf5016be28607577a35b04c3825d2a"
LINKED_ELF_SHA256 = "460ad3fd2ba9865665a39f2835307129d1d5a0d4114392008a5f45644f475a1b"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1013-owned-goty-cloud-depth-compare-atlas-rpcs3-v1"
CONFIG_MARKER = "# WP-1013 same-submit cloud depth-compare atlas."
DEPTH_COMPARE_ATLAS_SENTINEL = Path("USRDIR/openmw/wp1013-cloud-depth-compare-atlas.enabled")


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1013",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1013 cloud depth-compare atlas",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1012 centered cloud WPOS depth",
        source_checkpoint="bfb998f+WP1013-cloud-depth-compare-atlas",
        accepted_baseline_evidence="reports/runtime/wp1012-cloud-wpos-depth-centered-rpcs3-0001",
        result_purpose=(
            "classify the live RSX depth-compare behavior in one submit by "
            "drawing exact pass 2 cloud geometry as opaque magenta through "
            "NEVER, LESS, EQUAL, LEQUAL, GREATER, GEQUAL, and ALWAYS bands"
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
            "cloud_depth_compare_atlas_expected_pass": 2,
            "cloud_depth_compare_atlas_same_submit": True,
            "cloud_depth_compare_atlas_exact_geometry_mvp": True,
            "cloud_depth_compare_atlas_depth_test": True,
            "cloud_depth_compare_atlas_depth_write": False,
            "cloud_depth_compare_atlas_cull": "none",
            "cloud_depth_compare_atlas_blend": False,
            "cloud_depth_compare_atlas_fragment_program": "constant_magenta",
            "cloud_depth_compare_atlas_bands": [
                {"function": "never", "x": 0, "width": 183},
                {"function": "less", "x": 183, "width": 183},
                {"function": "equal", "x": 366, "width": 183},
                {"function": "lequal", "x": 549, "width": 183},
                {"function": "greater", "x": 732, "width": 183},
                {"function": "gequal", "x": 915, "width": 183},
                {"function": "always", "x": 1098, "width": 182},
            ],
            "wp1008_depth_disabled_ab_enabled": False,
            "wp1010_depth_census_enabled": False,
            "wp1011_wpos_depth_enabled": False,
            "wp1012_wpos_depth_centered_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1013 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1013 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1013 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1013 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1013 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1013 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1013 retains cloud raster-candidate tracing.\n",
            DEPTH_COMPARE_ATLAS_SENTINEL: b"WP-1013 enables the same-submit cloud depth-compare atlas.\n",
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1013":
        raise AssertionError("WP-1013 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        DEPTH_COMPARE_ATLAS_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1013 required sky/cloud sentinels are missing")
    prohibited = {
        "wp1002-suppress-clouds.enabled",
        "wp1005-cloud-front-face-compensation.enabled",
        "wp1006-cloud-frozen-pixel-ab.enabled",
        "wp1007-cloud-cull-disabled-ab.enabled",
        "wp1008-cloud-depth-disabled-ab.enabled",
        "wp1010-cloud-depth-census.enabled",
        "wp1011-cloud-wpos-depth.enabled",
        "wp1012-cloud-wpos-depth-centered.enabled",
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
        raise AssertionError("WP-1013 inherited a prior causal diagnostic sentinel")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
