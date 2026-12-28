#!/usr/bin/env python3
"""Stage the owner-only WP1010 pre-cloud depth-surface census."""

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
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1010-cloud-depth-census-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "8edb4ddb512adca740a2fd2779897d221c087de11ad7fcad1fc65020f3a8241b"
LINKED_ELF_SHA256 = "7c09bb1f3f8fcd5845854ed73569c1bb87412da6c7389d443ace17b3fe6552db"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1010-owned-goty-cloud-depth-census-rpcs3-v1"
CONFIG_MARKER = "# WP-1010 pre-cloud depth-surface census."
DEPTH_CENSUS_SENTINEL = Path("USRDIR/openmw/wp1010-cloud-depth-census.enabled")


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
        work_package="WP-1010",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1010 pre-cloud depth census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1009 source sky depth contract preserved",
        source_checkpoint="73e668b+WP1010-cloud-depth-census",
        accepted_baseline_evidence="reports/runtime/wp1008-cloud-depth-disabled-ab-rpcs3-0001",
        result_purpose=(
            "census the exact main-display depth surface immediately before "
            "the pass 2 cloud draw and compare it with CPU-projected cloud depth"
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
            "cloud_depth_census_expected_pass": 2,
            "cloud_depth_census_before_draw": True,
            "cloud_depth_census_width": 1280,
            "cloud_depth_census_height": 720,
            "cloud_depth_census_top_band_y_max": 266,
            "cloud_depth_source_compare": "less_equal",
            "cloud_depth_source_write": False,
            "cloud_depth_source_range": [0.0, 1.0],
            "wp1002_cloud_suppression_enabled": False,
            "wp1005_pre_backend_compensation_enabled": False,
            "wp1006_front_face_ab_enabled": False,
            "wp1007_cull_disabled_ab_enabled": False,
            "wp1008_depth_disabled_ab_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1010 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1010 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1010 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1010 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1010 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1010 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1010 retains cloud raster-candidate tracing.\n",
            DEPTH_CENSUS_SENTINEL: b"WP-1010 enables the pre-cloud depth-surface census.\n",
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1010":
        raise AssertionError("WP-1010 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        DEPTH_CENSUS_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1010 required sky/cloud sentinels are missing")
    prohibited = {
        "wp1002-suppress-clouds.enabled",
        "wp1005-cloud-front-face-compensation.enabled",
        "wp1006-cloud-frozen-pixel-ab.enabled",
        "wp1007-cloud-cull-disabled-ab.enabled",
        "wp1008-cloud-depth-disabled-ab.enabled",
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
        raise AssertionError("WP-1010 inherited a prior causal diagnostic sentinel")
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
