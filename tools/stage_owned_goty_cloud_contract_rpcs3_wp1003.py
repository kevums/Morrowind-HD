#!/usr/bin/env python3
"""Stage the owner-only WP1003 cloud texture/UV/clip contract probe."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp1003-cloud-contract-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "02b6582f6edff70599604bade59cd53fd73ead4e054e75518c340dcda865037e"
LINKED_ELF_SHA256 = "aaf5f2b1225f23fe51563df462ed4eca0f603ff3caa32c59949bd70fe0dc01df"
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp1003-owned-goty-cloud-contract-rpcs3-v1"
)
CONFIG_MARKER = "# WP-1003 cloud texture, UV, alpha, and clip contract probe."
CLOUD_CONTRACT_SENTINEL = Path("USRDIR/openmw/wp1003-cloud-contract.enabled")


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
        work_package="WP-1003",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1003 cloud contract probe",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1002 isolated native atmosphere and cloud passes",
        source_checkpoint="48e62a9+WP1003-cloud-contract",
        accepted_baseline_evidence="reports/runtime/wp1002-full-sky-rpcs3-0001",
        result_purpose=(
            "capture the submitted cloud pass source texture alpha, vertex alpha, "
            "UV transform, and clip/NDC coverage without changing rendering"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "sky_leaf_contract_capacity": 16,
            "sky_leaf_contract_expected_leaves": 3,
            "sky_leaf_contract_expected_unique_geometries": 2,
            "sky_native_program_expected": "sky",
            "sky_native_submissions_required": True,
            "cloud_contract_expected_pass": 2,
            "cloud_contract_one_shot": True,
            "wp1002_cloud_suppression_enabled": False,
            "production_behavior_changed": False,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: (
                b"WP-1003 retains accepted terrain blend layer ordinal two.\n"
            ),
            stage_wp1000.THIRD_LAYER_SENTINEL: (
                b"WP-1003 retains accepted terrain blend layer ordinal three.\n"
            ),
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: (
                b"WP-1003 retains the accepted sky and terrain route census.\n"
            ),
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: (
                b"WP-1003 retains exact live sky leaf tracing.\n"
            ),
            stage_wp1000.SKY_NATIVE_SENTINEL: (
                b"WP-1003 retains successful native sky submission tracing.\n"
            ),
            CLOUD_CONTRACT_SENTINEL: (
                b"WP-1003 enables the release-disabled cloud contract trace.\n"
            ),
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1003":
        raise AssertionError("WP-1003 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        CLOUD_CONTRACT_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1003 required sky/cloud sentinels are missing")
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
        raise AssertionError("WP-1003 inherited a prior causal diagnostic sentinel")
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
