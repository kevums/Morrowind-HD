#!/usr/bin/env python3
"""Stage the owner-only WP1014 cloud fragment depth/blend atlas."""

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
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1014-cloud-fragment-depth-blend-atlas-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "c391d7f17c14ea047e2e7ba7e9fbeb69fbbc2e4637dd3872d8b539d2a289e196"
LINKED_ELF_SHA256 = "5346ccb894538d6cfcf88cf9c9cc6f524949e5664dfe5c7447f427b71cc92850"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1014-owned-goty-cloud-fragment-depth-blend-atlas-rpcs3-v1"
CONFIG_MARKER = "# WP-1014 cloud fragment depth/blend atlas."
FRAGMENT_DEPTH_BLEND_ATLAS_SENTINEL = Path(
    "USRDIR/openmw/wp1014-cloud-fragment-depth-blend-atlas.enabled"
)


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
        work_package="WP-1014",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1014 cloud fragment depth/blend atlas",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1013 same-submit cloud depth-compare atlas",
        source_checkpoint="e8fa38e+WP1014-cloud-fragment-depth-blend-atlas",
        accepted_baseline_evidence="reports/runtime/wp1013-cloud-depth-compare-atlas-rpcs3-0001",
        result_purpose=(
            "separate production cloud fragment/depth interaction from alpha "
            "blend output by crossing LEQUAL versus depth disabled with "
            "blending enabled versus disabled in four same-submit bands"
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
            "cloud_fragment_depth_blend_atlas_expected_pass": 2,
            "cloud_fragment_depth_blend_atlas_same_submit": True,
            "cloud_fragment_depth_blend_atlas_exact_geometry_mvp": True,
            "cloud_fragment_depth_blend_atlas_fragment_program": "sky",
            "cloud_fragment_depth_blend_atlas_texture_binding": "source",
            "cloud_fragment_depth_blend_atlas_depth_write": False,
            "cloud_fragment_depth_blend_atlas_cull": "none",
            "cloud_fragment_depth_blend_atlas_bands": [
                {"condition": "lequal_blend_on", "x": 0, "width": 320},
                {"condition": "lequal_blend_off", "x": 320, "width": 320},
                {"condition": "depth_off_blend_on", "x": 640, "width": 320},
                {"condition": "depth_off_blend_off", "x": 960, "width": 320},
            ],
            "wp1010_depth_census_enabled": False,
            "wp1011_wpos_depth_enabled": False,
            "wp1012_wpos_depth_centered_enabled": False,
            "wp1013_depth_compare_atlas_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1014 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1014 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1014 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1014 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1014 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1014 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1014 retains cloud raster-candidate tracing.\n",
            FRAGMENT_DEPTH_BLEND_ATLAS_SENTINEL: b"WP-1014 enables the cloud fragment depth/blend atlas.\n",
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1014":
        raise AssertionError("WP-1014 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        FRAGMENT_DEPTH_BLEND_ATLAS_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1014 required sky/cloud sentinels are missing")
    prohibited = {
        "wp1002-suppress-clouds.enabled",
        "wp1005-cloud-front-face-compensation.enabled",
        "wp1006-cloud-frozen-pixel-ab.enabled",
        "wp1007-cloud-cull-disabled-ab.enabled",
        "wp1008-cloud-depth-disabled-ab.enabled",
        "wp1010-cloud-depth-census.enabled",
        "wp1011-cloud-wpos-depth.enabled",
        "wp1012-cloud-wpos-depth-centered.enabled",
        "wp1013-cloud-depth-compare-atlas.enabled",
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
        raise AssertionError("WP-1014 inherited a prior causal diagnostic sentinel")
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
