#!/usr/bin/env python3
"""Stage the owner-only WP1008 same-frame cloud depth-disabled A/B."""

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
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1008-cloud-depth-disabled-ab-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "8e6e04fea0c637453357ebd4382107242bf2ad31f3990958f18e44473b22f81f"
LINKED_ELF_SHA256 = "e5a1aee75c3cc7c3067b5eae2792f7b0e8998d6785edcf85de1f224a32b86c44"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1008-owned-goty-cloud-depth-disabled-ab-rpcs3-v1"
CONFIG_MARKER = "# WP-1008 same-frame cloud depth-disabled A/B."
DEPTH_DISABLED_AB_SENTINEL = Path("USRDIR/openmw/wp1008-cloud-depth-disabled-ab.enabled")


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
        work_package="WP-1008",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1008 cloud depth-disabled A/B",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1007 cull-disable-only pixel repair rejected",
        source_checkpoint="789cc5f+WP1008-cloud-depth-disabled-ab",
        accepted_baseline_evidence="reports/runtime/wp1007-cloud-cull-disabled-ab-rpcs3-0001",
        result_purpose=(
            "stream full-display readbacks with culling disabled for both draws "
            "and toggle only depth testing on the exact same pass 2 cloud packet"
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
            "cloud_depth_disabled_ab_expected_pass": 2,
            "cloud_depth_disabled_ab_same_submit": True,
            "cloud_depth_disabled_ab_both_cull_enabled": False,
            "cloud_depth_disabled_ab_control_depth_enabled": True,
            "cloud_depth_disabled_ab_variant_depth_enabled": False,
            "cloud_depth_disabled_ab_width": 1280,
            "cloud_depth_disabled_ab_height": 720,
            "wp1002_cloud_suppression_enabled": False,
            "wp1005_pre_backend_compensation_enabled": False,
            "wp1006_front_face_ab_enabled": False,
            "wp1007_cull_disabled_ab_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1008 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1008 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1008 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1008 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1008 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1008 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1008 retains cloud cull and raster-candidate tracing.\n",
            DEPTH_DISABLED_AB_SENTINEL: b"WP-1008 enables the same-submit cloud depth-disabled A/B.\n",
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1008":
        raise AssertionError("WP-1008 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        DEPTH_DISABLED_AB_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1008 required sky/cloud sentinels are missing")
    prohibited = {
        "wp1002-suppress-clouds.enabled",
        "wp1005-cloud-front-face-compensation.enabled",
        "wp1006-cloud-frozen-pixel-ab.enabled",
        "wp1007-cloud-cull-disabled-ab.enabled",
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
        raise AssertionError("WP-1008 inherited a prior causal diagnostic sentinel")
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
    result = build_stage(args.source_stage, args.eboot, args.output_root, args.data_root, args.profile, args.reference_audit, args.force)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
