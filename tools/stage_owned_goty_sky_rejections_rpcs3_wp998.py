#!/usr/bin/env python3
"""Stage the owner-only WP998 ordered sky bridge rejection trace."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp998-sky-rejections-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "b36c2286e376327b9bad30370c871a0a05ccbf7d6ab901a9e40362f481e87a31"
LINKED_ELF_SHA256 = "d6b1efa956da75a459ac6144f9f1fc63ec01d739e598ce3b0bcc286a835f2d48"
CONFIG_MARKER = "# WP-998 ordered sky bridge rejection trace."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
ENVIRONMENT_CENSUS_SENTINEL = Path("USRDIR/openmw/wp967-environment-census.enabled")
SKY_REJECTIONS_SENTINEL = Path("USRDIR/openmw/wp998-sky-rejections.enabled")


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
        work_package="WP-998",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-998 ordered sky bridge rejection trace",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-997 three native sky bridge rejections",
        source_checkpoint="111b16b+WP998-sky-rejection-reasons",
        accepted_baseline_evidence="reports/runtime/wp997-render-bin-invocations-rpcs3-0001",
        result_purpose=(
            "record the ordered RejectReason value for every sky leaf rejected "
            "by the native bridge at the repaired shipwreck camera"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_expected_leaves": 33,
            "sky_rejection_reason_retention": 8,
            "sky_rejection_expected_leaves": 3,
            "sky_rejection_records_ordered_reasons": True,
            "sky_rejection_records_last_reason": True,
            "wp997_render_bin_invocations_enabled": False,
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
            SECOND_LAYER_SENTINEL: b"WP-998 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-998 retains accepted terrain blend layer ordinal three.\n",
            ENVIRONMENT_CENSUS_SENTINEL: b"WP-998 retains the sky and terrain route census.\n",
            SKY_REJECTIONS_SENTINEL: b"WP-998 enables the release-disabled ordered sky rejection trace.\n",
        },
    )
    if result["work_package"] != "WP-998":
        raise AssertionError("WP-998 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        SKY_REJECTIONS_SENTINEL.name,
        "wp967-environment-census.enabled",
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-998 required rejection/census sentinels are missing")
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
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-998 inherited a prior causal diagnostic sentinel")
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
        args.output_root or (ROOT / "artifacts/diagnostics/wp998-owned-goty-sky-rejections-rpcs3-v1"),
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
