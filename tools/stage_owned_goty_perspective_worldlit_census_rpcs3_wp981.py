#!/usr/bin/env python3
"""Stage the owner-only WP981 perspective WorldLit census."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp981-perspective-worldlit-census-nativepack-v2/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "1e114f1d7579f340f0dc814d9a536c23db8858ce3dd8724e160359f1838858d9"
LINKED_ELF_SHA256 = (
    "5ec51bd7e2f1969accc19264235db56c0c4c4d391aa88af68d23323e83a52d19"
)
CONFIG_MARKER = "# WP-981 perspective WorldLit census."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
PERSPECTIVE_WORLDLIT_CENSUS_SENTINEL = Path(
    "USRDIR/openmw/wp981-perspective-worldlit-census.enabled"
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
        work_package="WP-981",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-981 perspective WorldLit census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-980 rejected orthographic terrain causality",
        source_checkpoint="972d2c4+WP981-perspective-worldlit-census",
        accepted_baseline_evidence=(
            "reports/runtime/wp979-environment-transform-census-rpcs3-0003"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "observing only successful perspective WorldLit submissions deeply "
            "enough to separate initial-cabin and post-door exterior geometry"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "perspective_worldlit_census_record_limit": 256,
            "perspective_worldlit_census_expected_records": 60,
            "perspective_worldlit_census_initial_cabin_records_expected": 7,
            "perspective_worldlit_census_post_door_exterior_records_expected": 53,
            "perspective_worldlit_census_mixed_w_records_expected": 20,
            "perspective_worldlit_census_initial_cabin_mixed_w_expected": 4,
            "perspective_worldlit_census_post_door_exterior_mixed_w_expected": 16,
            "perspective_worldlit_census_phase_boundary": (
                "first new mesh_primitive identity after seven cabin records"
            ),
            "perspective_worldlit_census_unique_key": (
                "phase_mesh_primitive"
            ),
            "perspective_worldlit_census_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp981_perspective_worldlit_census.txt"
            ),
            "perspective_worldlit_census_after_successful_submit": True,
            "perspective_worldlit_census_projection": "perspective_only",
            "perspective_worldlit_census_environment_route": "ordinary_only",
            "perspective_worldlit_census_release_default": False,
            "perspective_worldlit_census_diagnostic_submissions": 0,
            "rendering_behavior_changed": False,
            "orthographic_terrain_guard_enabled": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-981 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-981 retains accepted terrain blend layer ordinal three.\n"
            ),
            PERSPECTIVE_WORLDLIT_CENSUS_SENTINEL: (
                b"WP-981 records successful perspective ordinary WorldLit "
                b"geometry and transforms without changing rendering.\n"
            ),
        },
    )
    if result["work_package"] != "WP-981":
        raise AssertionError("WP-981 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-981 must preserve the accepted terrain mapper")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        PERSPECTIVE_WORLDLIT_CENSUS_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-981 required sentinels are missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
        "wp975-terrain-blend-write-normals.enabled",
        "wp977-terrain-blend-deep-census.enabled",
        "wp979-environment-transform-census.enabled",
        "wp980-orthographic-terrain-guard.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-981 inherited a prior causal or census diagnostic")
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
            "wp981-owned-goty-perspective-worldlit-census-rpcs3-v2"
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
