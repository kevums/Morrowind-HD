#!/usr/bin/env python3
"""Stage the owner-only WP979 environment transform census."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp979-environment-transform-census-nativepack-v3/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "5dc2eb3c33e245e779eb8ccab5369f1dccabe408e78b9aceb58c8cde43fba22d"
LINKED_ELF_SHA256 = (
    "066510ac1431c78e04975bcb1097be09a4c1445ed29c4395ecf1f5b2995c2659"
)
CONFIG_MARKER = "# WP-979 environment transform census."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
TRANSFORM_CENSUS_SENTINEL = Path(
    "USRDIR/openmw/wp979-environment-transform-census.enabled"
)


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    mode: str,
    force: bool,
) -> dict[str, object]:
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        mode,
        force,
        work_package="WP-979",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-979 environment transform census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-978 accepted complete encountered terrain",
        source_checkpoint="ff440b1+WP979-environment-transform-census",
        accepted_baseline_evidence=(
            "reports/runtime/wp978-terrain-blend-third-layer-rpcs3-0001"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "preserving all encountered terrain submissions while recording "
            "a bounded post-submit census of environment local, model-view, "
            "projection, clip, and NDC transform behavior"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "terrain_blend_expected_resource_submissions": 33,
            "terrain_blend_expected_rsx_submissions": 33,
            "terrain_base_expected_resource_submissions": 16,
            "environment_transform_census_expected_records": 104,
            "environment_transform_census_record_limit": 256,
            "environment_transform_census_diagnostic_submissions": 0,
            "environment_transform_census_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp979_environment_transform_census.txt"
            ),
            "environment_transform_census_release_default": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-979 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-979 retains accepted terrain blend layer ordinal three.\n"
            ),
            TRANSFORM_CENSUS_SENTINEL: (
                b"WP-979 records environment transform evidence after "
                b"successful native submission without changing rendering.\n"
            ),
        },
    )
    if result["work_package"] != "WP-979":
        raise AssertionError("WP-979 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-979 must preserve WP-970 terrain submission")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        TRANSFORM_CENSUS_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-979 required sentinels are missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
        "wp975-terrain-blend-write-normals.enabled",
        "wp977-terrain-blend-deep-census.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-979 inherited an unrelated diagnostic")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument(
        "--mode", choices=stage_wp969.ROUTE_MODES, default="combined"
    )
    parser.add_argument("--output-root", type=Path)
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
        args.output_root
        or (
            ROOT
            / "artifacts/diagnostics/"
            "wp979-owned-goty-environment-transform-census-rpcs3-v3"
        ),
        args.data_root,
        args.profile,
        args.reference_audit,
        args.mode,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
