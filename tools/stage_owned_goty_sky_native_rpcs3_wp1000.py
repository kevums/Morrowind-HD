#!/usr/bin/env python3
"""Stage the owner-only WP1000 exact native sky submission probe."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1000-sky-nativepack-v2/EBOOT.BIN"
EBOOT_SHA256 = "c0a1405142fd907ee049524b8a7cd1dd6909d4f25ce05efa7a5df5b0b2ae7fe1"
LINKED_ELF_SHA256 = "f439ee40066b65fe72f1b499632aec7bcd41c1682062992e6f63c6d1d3d4807e"
CONFIG_MARKER = "# WP-1000 exact native sky submission probe."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
ENVIRONMENT_CENSUS_SENTINEL = Path("USRDIR/openmw/wp967-environment-census.enabled")
SKY_LEAF_CONTRACT_SENTINEL = Path("USRDIR/openmw/wp999-sky-leaf-contract.enabled")
SKY_NATIVE_SENTINEL = Path("USRDIR/openmw/wp1000-sky-native.enabled")


def build_stage(source_stage: Path, eboot: Path, output_root: Path, data_root: Path,
                profile_path: Path, reference_audit_path: Path, mode: str,
                force: bool) -> dict[str, object]:
    result = stage_wp969.build_stage(
        source_stage, eboot, output_root, data_root, profile_path,
        reference_audit_path, mode, force,
        work_package="WP-1000",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1000 exact native sky submission probe",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-999 complete captured sky leaf contracts",
        source_checkpoint="e0cc8a2+WP1000-native-sky",
        accepted_baseline_evidence="reports/runtime/wp999-sky-leaf-contract-rpcs3-0002",
        result_purpose=(
            "confirm the live atmosphere/cloud pass and opacity uniforms, exact "
            "finite sky mapping, and successful native RSX submissions"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_expected_leaves": 33,
            "sky_leaf_contract_capacity": 16,
            "sky_leaf_contract_expected_leaves": 3,
            "sky_leaf_contract_expected_unique_geometries": 2,
            "sky_leaf_contract_pre_validation": False,
            "sky_leaf_contract_one_shot_per_geometry": True,
            "sky_native_program_expected": "sky",
            "sky_native_submissions_required": True,
            "wp998_sky_rejections_enabled": False,
            "wp997_render_bin_invocations_enabled": False,
            "wp996_sky_lifecycle_enabled": False,
            "wp995_sky_bin_override_enabled": False,
            "wp994_compound_dbvt_bypass_retained": True,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "rendering_behavior_changed": True,
            "player_placement_algorithm_changed": False,
            "collision_behavior_changed": True,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: b"WP-1000 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-1000 retains accepted terrain blend layer ordinal three.\n",
            ENVIRONMENT_CENSUS_SENTINEL: b"WP-1000 retains the sky and terrain route census.\n",
            SKY_LEAF_CONTRACT_SENTINEL: b"WP-1000 retains the release-disabled sky leaf trace for live native validation.\n",
            SKY_NATIVE_SENTINEL: b"WP-1000 enables exact native sky submission tracing.\n",
        },
    )
    if result["work_package"] != "WP-1000":
        raise AssertionError("WP-1000 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name, THIRD_LAYER_SENTINEL.name,
        SKY_LEAF_CONTRACT_SENTINEL.name, SKY_NATIVE_SENTINEL.name,
        "wp967-environment-census.enabled",
        "wp967-route-sky.enabled", "wp967-route-terrain.enabled",
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-1000 required leaf-contract/census sentinels are missing")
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
        "wp997-render-bin-invocations.enabled",
        "wp998-sky-rejections.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-1000 inherited a prior causal diagnostic sentinel")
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
        args.source_stage, args.eboot,
        args.output_root or (ROOT / "artifacts/diagnostics/wp1000-owned-goty-sky-native-rpcs3-v2"),
        args.data_root, args.profile, args.reference_audit, args.mode, args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
