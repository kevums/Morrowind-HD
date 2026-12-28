#!/usr/bin/env python3
"""Stage the owner-only WP993 shipwreck compound-child RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp993-compound-child-trace-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "839499be9c5814173b21d8686be4ed86a491a38843496ed7f87559cd95dca70c"
LINKED_ELF_SHA256 = (
    "cbb786f892cb438456fe64e789ecad57f5c30ff96298bb01b422bdfc444373ad"
)
CONFIG_MARKER = "# WP-993 shipwreck compound child trace."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
COMPOUND_CHILD_SENTINEL = Path("USRDIR/openmw/wp993-compound-child-trace.enabled")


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
        work_package="WP-993",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-993 shipwreck compound child trace",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-992 runtime shipwreck narrowphase isolation",
        source_checkpoint="f6fc225+WP993-compound-child-trace",
        accepted_baseline_evidence="reports/runtime/wp992-collision-query-rpcs3-0001",
        result_purpose=(
            "compare all 22 loaded shipwreck compound child transforms, AABBs, "
            "triangle counts, selected owner triangle vertices, manual center-ray "
            "intersections, per-child BVH enumeration, and direct child raycasts"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "compound_child_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp993_compound_child_trace.txt"
            ),
            "compound_child_release_default": False,
            "compound_child_target_cell": [16, 4],
            "compound_child_target_reference": "ex_de_shipwreck",
            "compound_child_expected_children": 22,
            "compound_child_expected_triangles": 530,
            "compound_child_selected_blocks": [211, 233],
            "compound_child_selected_triangles": {
                "211": [14, 15],
                "233": [14, 16, 51],
            },
            "compound_child_records_all_transforms_and_aabbs": True,
            "compound_child_records_manual_triangle_intersections": True,
            "compound_child_records_direct_per_child_rays": True,
            "compound_child_mutates_production_state": False,
            "rendering_behavior_changed": False,
            "player_placement_behavior_changed": False,
            "collision_behavior_changed": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: b"WP-993 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-993 retains accepted terrain blend layer ordinal three.\n",
            COMPOUND_CHILD_SENTINEL: (
                b"WP-993 records loaded compound children and triangles without "
                b"changing engine behavior.\n"
            ),
        },
    )
    if result["work_package"] != "WP-993":
        raise AssertionError("WP-993 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        COMPOUND_CHILD_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-993 required sentinels are missing")
    prohibited = {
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
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-993 inherited a prior causal diagnostic sentinel")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--mode", choices=stage_wp969.ROUTE_MODES, default="combined")
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root
        or (ROOT / "artifacts/diagnostics/wp993-owned-goty-compound-child-rpcs3-v1"),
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
