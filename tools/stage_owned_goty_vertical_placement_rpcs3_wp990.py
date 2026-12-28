#!/usr/bin/env python3
"""Stage the owner-only WP990 vertical-placement RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp990-vertical-placement-trace-nativepack-v1/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "c9c898b370f301049662bda48f3d086480b228d8829ed066139dd79831e699bf"
LINKED_ELF_SHA256 = (
    "6cc1be2a562a16fe9bd204e9961c4f3c62202c309c00611b21ebeb03ad89c6e8"
)
CONFIG_MARKER = "# WP-990 vertical placement trace."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
VERTICAL_PLACEMENT_SENTINEL = Path(
    "USRDIR/openmw/wp990-vertical-placement-trace.enabled"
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
        work_package="WP-990",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-990 vertical placement trace",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-989 factored owner shipwreck instance and camera",
        source_checkpoint="9a1a154+WP990-vertical-placement-trace",
        accepted_baseline_evidence=(
            "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel from Unknown Shipwreck, Cabin "
            "to exterior cell (16,4), correlating the owner door destination, "
            "forced adjustPosition traceDown, shipwreck collision object, and "
            "bounded post-transition player, physics, and camera height"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "vertical_placement_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp990_vertical_placement_trace.txt"
            ),
            "vertical_placement_release_default": False,
            "vertical_placement_target_cell": [16, 4],
            "vertical_placement_target_reference": "ex_de_shipwreck",
            "vertical_placement_update_limit": 512,
            "vertical_placement_dense_update_limit": 64,
            "vertical_placement_sparse_update_stride": 8,
            "vertical_placement_records_adjust_position": True,
            "vertical_placement_records_trace_down": True,
            "vertical_placement_records_identifying_ray": True,
            "vertical_placement_records_shipwreck_collision_aabb": True,
            "vertical_placement_records_player_physics": True,
            "vertical_placement_records_camera_height": True,
            "vertical_placement_records_terrain_and_water": True,
            "rendering_behavior_changed": False,
            "player_placement_behavior_changed": False,
            "collision_behavior_changed": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-990 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-990 retains accepted terrain blend layer ordinal three.\n"
            ),
            VERTICAL_PLACEMENT_SENTINEL: (
                b"WP-990 records vertical placement and shipwreck collision "
                b"state without changing engine behavior.\n"
            ),
        },
    )
    if result["work_package"] != "WP-990":
        raise AssertionError("WP-990 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-990 must preserve the accepted terrain mapper")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        VERTICAL_PLACEMENT_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-990 required sentinels are missing")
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
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-990 inherited a prior causal or census diagnostic")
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
            "wp990-owned-goty-vertical-placement-rpcs3-v1"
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
