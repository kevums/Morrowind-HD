#!/usr/bin/env python3
"""Stage the owner-only WP994 PS3 NIF compound DBVT bypass A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp994-nif-compound-dbvt-bypass-nativepack-v1/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "203f6962e86c655008d6348a491cc5938328b33137bf8cf16276a2a6cd5ea313"
LINKED_ELF_SHA256 = (
    "85fe3628b8c8d0ed16cb6ff3037f52e20fc43f0b6022cdec216d2eba5246e075"
)
CONFIG_MARKER = "# WP-994 PS3 NIF compound DBVT bypass A/B."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
COLLISION_QUERY_SENTINEL = Path("USRDIR/openmw/wp992-collision-query-trace.enabled")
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
        work_package="WP-994",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-994 NIF compound DBVT bypass A/B",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-993 loaded shipwreck compound-tree isolation",
        source_checkpoint="f797e8c+WP994-nif-compound-dbvt-bypass",
        accepted_baseline_evidence="reports/runtime/wp993-compound-child-rpcs3-0001",
        result_purpose=(
            "A/B the PS3-only NIF compound construction repair using WP992 "
            "compound-level ray/sweep diagnostics and WP993 loaded-child/tree "
            "diagnostics on the same ordinary owner cabin-door route"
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
            "compound_child_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp993_compound_child_trace.txt"
            ),
            "compound_dbvt_bypass_target_cell": [16, 4],
            "compound_dbvt_bypass_target_reference": "ex_de_shipwreck",
            "compound_dbvt_bypass_ps3_only": True,
            "compound_dbvt_bypass_release_default": True,
            "compound_dbvt_bypass_loader_constructor_changed": True,
            "compound_dbvt_bypass_instance_copy_constructor_changed": True,
            "compound_dbvt_bypass_expected_dynamic_tree": False,
            "compound_dbvt_bypass_expected_children": 22,
            "compound_dbvt_bypass_expected_triangles": 530,
            "compound_dbvt_bypass_uses_bullet_linear_child_fallback": True,
            "compound_dbvt_bypass_mesh_transform_filter_changes": False,
            "collision_query_mutates_production_state": False,
            "compound_child_mutates_production_state": False,
            "rendering_behavior_changed": False,
            "player_placement_algorithm_changed": False,
            "collision_behavior_changed": True,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: b"WP-994 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-994 retains accepted terrain blend layer ordinal three.\n",
            COLLISION_QUERY_SENTINEL: (
                b"WP-994 reuses WP-992 compound-level query observations for A/B.\n"
            ),
            COMPOUND_CHILD_SENTINEL: (
                b"WP-994 reuses WP-993 loaded-child observations for A/B.\n"
            ),
        },
    )
    if result["work_package"] != "WP-994":
        raise AssertionError("WP-994 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        COLLISION_QUERY_SENTINEL.name,
        COMPOUND_CHILD_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-994 required A/B sentinels are missing")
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
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-994 inherited a prior causal diagnostic sentinel")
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
        or (ROOT / "artifacts/diagnostics/wp994-owned-goty-compound-dbvt-rpcs3-v1"),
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
