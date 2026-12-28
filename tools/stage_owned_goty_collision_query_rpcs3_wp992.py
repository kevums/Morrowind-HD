#!/usr/bin/env python3
"""Stage the owner-only WP992 shipwreck collision-query RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp992-collision-query-trace-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "61204d8bb945012ada71c2918807d915486ed73d63bcb1f0bfe934a499b0f6b4"
LINKED_ELF_SHA256 = (
    "d5815b5af6aa16a9df093c3dfe9bd01cca9478b16513ebac9f8f5b4a193bb524"
)
CONFIG_MARKER = "# WP-992 shipwreck collision query trace."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
COLLISION_QUERY_SENTINEL = Path(
    "USRDIR/openmw/wp992-collision-query-trace.enabled"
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
        work_package="WP-992",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-992 shipwreck collision query trace",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-991 owner shipwreck collision support proof",
        source_checkpoint="e3e09ee+WP992-collision-query-trace",
        accepted_baseline_evidence=(
            "reports/runtime/wp990-vertical-placement-rpcs3-0001"
        ),
        result_purpose=(
            "observe the loaded owner shipwreck Bullet proxy, group, mask, "
            "world membership, direct and global ray narrowphase, direct and "
            "global actor-shape sweep, and unchanged MovementSolver traceDown "
            "result at the ordinary cabin-door destination"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "collision_query_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp992_collision_query_trace.txt"
            ),
            "collision_query_release_default": False,
            "collision_query_target_cell": [16, 4],
            "collision_query_target_reference": "ex_de_shipwreck",
            "collision_query_records_proxy_and_world_membership": True,
            "collision_query_records_filter_group_and_mask": True,
            "collision_query_records_direct_and_global_rays": True,
            "collision_query_records_direct_and_global_actor_sweeps": True,
            "collision_query_records_movement_solver_result": True,
            "collision_query_mutates_production_state": False,
            "rendering_behavior_changed": False,
            "player_placement_behavior_changed": False,
            "collision_behavior_changed": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-992 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-992 retains accepted terrain blend layer ordinal three.\n"
            ),
            COLLISION_QUERY_SENTINEL: (
                b"WP-992 records shipwreck collision query state without "
                b"changing engine behavior.\n"
            ),
        },
    )
    if result["work_package"] != "WP-992":
        raise AssertionError("WP-992 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-992 must preserve the accepted terrain mapper")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        COLLISION_QUERY_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-992 required sentinels are missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
        "wp975-terrain-blend-write-normals.enabled",
        "wp977-terrain-blend-deep-census.enabled",
        "wp979-environment-transform-census.enabled",
        "wp980-orthographic-terrain-guard.enabled",
        "wp981-perspective-worldlit-census.enabled",
        "wp982-post-door-mixed-w-guard.enabled",
        "wp983-post-door-all-negative-w-guard.enabled",
        "wp983-post-door-all-negative-w-control.enabled",
        "wp984-matrix-convention-anchor.enabled",
        "wp985-contribution-atlas.enabled",
        "wp986-identity-overlay.enabled",
        "wp987-dominant-shape-control.enabled",
        "wp987-dominant-shape-suppression.enabled",
        "wp990-vertical-placement-trace.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-992 inherited a prior causal or census diagnostic")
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
            / "artifacts/diagnostics/wp992-owned-goty-collision-query-rpcs3-v1"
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
