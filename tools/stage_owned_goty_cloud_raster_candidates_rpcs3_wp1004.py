#!/usr/bin/env python3
"""Stage the owner-only WP1004 cloud raster-candidate contract probe."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_cloud_contract_rpcs3_wp1003 as stage_wp1003
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp1004-cloud-raster-candidates-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "631e2ea42c039913d5558b198f00f347e80513ae1177432b537da19d4dd8fc16"
LINKED_ELF_SHA256 = "52a8512d1262fc32781d9ce555e622ebd03e7096304803a19d2d0e42f885dc11"
DEFAULT_OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp1004-owned-goty-cloud-raster-candidates-rpcs3-v1"
)
CONFIG_MARKER = "# WP-1004 cloud cull, winding, and raster-candidate probe."
RASTER_CANDIDATES_SENTINEL = Path(
    "USRDIR/openmw/wp1004-cloud-raster-candidates.enabled"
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
        work_package="WP-1004",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1004 cloud raster candidates",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1003 valid submitted cloud input and clip signal",
        source_checkpoint="686e9ef+WP1004-cloud-raster-candidates",
        accepted_baseline_evidence="reports/runtime/wp1003-cloud-contract-rpcs3-0001",
        result_purpose=(
            "apply the resolved RSX front-winding and cull rule to every "
            "clip-surviving cloud triangle and classify alpha-bearing raster candidates"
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
            "wp1002_cloud_suppression_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: (
                b"WP-1004 retains accepted terrain blend layer ordinal two.\n"
            ),
            stage_wp1000.THIRD_LAYER_SENTINEL: (
                b"WP-1004 retains accepted terrain blend layer ordinal three.\n"
            ),
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: (
                b"WP-1004 retains the accepted sky and terrain route census.\n"
            ),
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: (
                b"WP-1004 retains exact live sky leaf tracing.\n"
            ),
            stage_wp1000.SKY_NATIVE_SENTINEL: (
                b"WP-1004 retains successful native sky submission tracing.\n"
            ),
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: (
                b"WP-1004 retains the accepted cloud input and clip trace.\n"
            ),
            RASTER_CANDIDATES_SENTINEL: (
                b"WP-1004 enables cloud cull, winding, and raster candidate tracing.\n"
            ),
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1004":
        raise AssertionError("WP-1004 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        RASTER_CANDIDATES_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1004 required sky/cloud sentinels are missing")
    prohibited = {
        "wp1002-suppress-clouds.enabled",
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
        raise AssertionError("WP-1004 inherited a prior causal diagnostic sentinel")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp895.DEFAULT_REFERENCE_AUDIT,
    )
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
