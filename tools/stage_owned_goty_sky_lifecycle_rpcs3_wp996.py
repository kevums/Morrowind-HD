#!/usr/bin/env python3
"""Stage the owner-only WP996 supported-camera sky lifecycle trace."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp996-sky-lifecycle-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "38a5277b85e4dd182eac493c5c8d4c91c06a25c8669a93935e98f4fddebf8baa"
LINKED_ELF_SHA256 = "2f08e696d335c3cfcdbb2a4d9b52ba0ae3abe5d1fe35cbdadccfb8ebb9908c14"
CONFIG_MARKER = "# WP-996 supported-camera sky lifecycle trace."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
ENVIRONMENT_CENSUS_SENTINEL = Path("USRDIR/openmw/wp967-environment-census.enabled")
SKY_LIFECYCLE_SENTINEL = Path("USRDIR/openmw/wp996-sky-lifecycle.enabled")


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
        work_package="WP-996",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-996 supported-camera sky lifecycle trace",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-995 negative sky render-bin diagnosis",
        source_checkpoint="841f63e+WP996-sky-lifecycle-trace",
        accepted_baseline_evidence="reports/runtime/wp995-sky-bin-rpcs3-0001",
        result_purpose=(
            "trace sky creation, enablement, child population, node masks, camera "
            "cull masks, and inherited render-bin mode from the repaired shipwreck "
            "camera without enabling the rejected WP995 render-bin override"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "sky_lifecycle_target_cell": [16, 4],
            "sky_lifecycle_supported_placement_required": True,
            "sky_lifecycle_release_default": False,
            "sky_lifecycle_records_creation_and_enablement": True,
            "sky_lifecycle_records_child_counts": True,
            "sky_lifecycle_records_node_and_camera_masks": True,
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
            SECOND_LAYER_SENTINEL: b"WP-996 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-996 retains accepted terrain blend layer ordinal three.\n",
            ENVIRONMENT_CENSUS_SENTINEL: b"WP-996 enables the existing sky and terrain route census.\n",
            SKY_LIFECYCLE_SENTINEL: b"WP-996 enables the release-disabled sky lifecycle trace.\n",
        },
    )
    if result["work_package"] != "WP-996":
        raise AssertionError("WP-996 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        SKY_LIFECYCLE_SENTINEL.name,
        "wp967-environment-census.enabled",
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-996 required lifecycle/census sentinels are missing")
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
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-996 inherited a prior causal diagnostic sentinel")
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
        args.output_root or (ROOT / "artifacts/diagnostics/wp996-owned-goty-sky-lifecycle-rpcs3-v1"),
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
