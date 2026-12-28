#!/usr/bin/env python3
"""Stage the owner-only WP997 native render-bin invocation census."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp997-render-bin-invocations-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "90ac2a66c5d05aa5235b166db9e496a35d07812116fde562d868a016001e30e9"
LINKED_ELF_SHA256 = "2705bc5698abf58eb89d0ed5c0d67c8db6ff2e4ee3bee4b8439772a784f7ea69"
CONFIG_MARKER = "# WP-997 native render-bin invocation census."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
ENVIRONMENT_CENSUS_SENTINEL = Path("USRDIR/openmw/wp967-environment-census.enabled")
INVOCATION_SENTINEL = Path("USRDIR/openmw/wp997-render-bin-invocations.enabled")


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
        work_package="WP-997",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-997 native render-bin invocation census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-996 populated sky lifecycle/cull boundary",
        source_checkpoint="24fe7c4+WP997-render-bin-invocations",
        accepted_baseline_evidence="reports/runtime/wp996-sky-lifecycle-rpcs3-0001",
        result_purpose=(
            "enumerate every native render-bin callback invocation and its bin "
            "topology/per-invocation environment extraction at the repaired "
            "shipwreck camera"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_expected_leaves": 33,
            "render_bin_invocation_limit": 16384,
            "render_bin_invocation_records_direct_leaves": True,
            "render_bin_invocation_records_state_graph_leaves": True,
            "render_bin_invocation_records_child_topology": True,
            "render_bin_invocation_records_callback_identity": True,
            "render_bin_invocation_records_environment_extraction": True,
            "wp996_sky_lifecycle_enabled": False,
            "wp995_sky_bin_override_enabled": False,
            "wp994_compound_dbvt_bypass_retained": True,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "rendering_behavior_changed": False,
            "player_placement_algorithm_changed": False,
            "collision_behavior_changed": True,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: b"WP-997 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-997 retains accepted terrain blend layer ordinal three.\n",
            ENVIRONMENT_CENSUS_SENTINEL: b"WP-997 retains the sky and terrain route census.\n",
            INVOCATION_SENTINEL: b"WP-997 enables the release-disabled native callback invocation census.\n",
        },
    )
    if result["work_package"] != "WP-997":
        raise AssertionError("WP-997 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        INVOCATION_SENTINEL.name,
        "wp967-environment-census.enabled",
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-997 required invocation/census sentinels are missing")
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
        "wp993-compound-child-trace.enabled",
        "wp995-sky-bin-override.enabled",
        "wp996-sky-lifecycle.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-997 inherited a prior causal diagnostic sentinel")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--mode", choices=stage_wp969.ROUTE_MODES, default="combined")
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root or (ROOT / "artifacts/diagnostics/wp997-owned-goty-render-bin-invocations-rpcs3-v1"),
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
