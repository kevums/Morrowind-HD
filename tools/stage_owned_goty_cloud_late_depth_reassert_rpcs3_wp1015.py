#!/usr/bin/env python3
"""Stage the owner-only WP1015 late cloud depth-state reassertion A/B."""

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
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1015-cloud-late-depth-reassert-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "133500f4f22d33c5d7ae2d8a8a47d54a4038e40a42c2065533924e062f709006"
LINKED_ELF_SHA256 = "ff8e8bcfa1521107e59938f22805a226b070115c51b59a58b8fbe4b9ddea8551"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1015-owned-goty-cloud-late-depth-reassert-rpcs3-v1"
CONFIG_MARKER = "# WP-1015 late cloud depth-state reassertion A/B."
LATE_DEPTH_REASSERT_SENTINEL = Path(
    "USRDIR/openmw/wp1015-cloud-late-depth-reassert.enabled"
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
        work_package="WP-1015",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1015 late cloud depth reassertion",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1014 production cloud fragment depth/blend atlas",
        source_checkpoint="a04f63d+WP1015-cloud-late-depth-reassert",
        accepted_baseline_evidence="reports/runtime/wp1014-cloud-fragment-depth-blend-atlas-rpcs3-0001",
        result_purpose=(
            "confirm the smallest state-preserving repair candidate by "
            "changing only a late depth-test enable plus LEQUAL reassertion "
            "between paired production cloud draws"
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
            "cloud_late_depth_reassert_expected_pass": 2,
            "cloud_late_depth_reassert_same_submit": True,
            "cloud_late_depth_reassert_exact_geometry_mvp": True,
            "cloud_late_depth_reassert_changed_commands": [
                "depth_test_enable",
                "depth_func_lequal",
            ],
            "cloud_late_depth_reassert_unchanged_state": [
                "depth_write",
                "cull",
                "scissor",
                "fragment_program",
                "texture_binding",
                "blend",
                "geometry",
                "viewport",
            ],
            "wp1013_depth_compare_atlas_enabled": False,
            "wp1014_fragment_depth_blend_atlas_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1015 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1015 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1015 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1015 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1015 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1015 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1015 retains cloud raster-candidate tracing.\n",
            LATE_DEPTH_REASSERT_SENTINEL: b"WP-1015 enables the late cloud depth-state reassertion A/B.\n",
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1015":
        raise AssertionError("WP-1015 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        LATE_DEPTH_REASSERT_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1015 required sky/cloud sentinels are missing")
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
        "wp1014-cloud-fragment-depth-blend-atlas.enabled",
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
        raise AssertionError("WP-1015 inherited a prior causal diagnostic sentinel")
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
