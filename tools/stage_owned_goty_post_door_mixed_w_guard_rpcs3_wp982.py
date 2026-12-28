#!/usr/bin/env python3
"""Stage the owner-only WP982 post-door mixed-W causal guard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp982-post-door-mixed-w-guard-nativepack-v5/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "339001704676bca56980fa4774ebe596f020ffd4a9a851603bd3b90aba4f81c3"
LINKED_ELF_SHA256 = (
    "f6133d212cb6c100c4248f2ce1fddce5830cc8644b127342ebc4d3786da9c8d2"
)
CONFIG_MARKER = "# WP-982 post-door mixed-W causal guard."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
POST_DOOR_MIXED_W_GUARD_SENTINEL = Path(
    "USRDIR/openmw/wp982-post-door-mixed-w-guard.enabled"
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
        work_package="WP-982",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-982 post-door mixed-W causal guard",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-981 perspective WorldLit census",
        source_checkpoint="8c2a774+WP982-post-door-mixed-w-guard",
        accepted_baseline_evidence=(
            "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "causally suppressing only the sixteen unique post-door perspective "
            "ordinary WorldLit identities that first straddle clip-space W"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "post_door_mixed_w_guard_record_limit": 256,
            "post_door_mixed_w_guard_expected_minimum_unique_decisions": 23,
            "post_door_mixed_w_guard_expected_initial_cabin_retentions": 7,
            "post_door_mixed_w_guard_expected_unique_candidates": 16,
            "post_door_mixed_w_guard_phase_boundary": (
                "first new mesh_primitive identity after seven cabin identities"
            ),
            "post_door_mixed_w_guard_unique_key": "phase_mesh_primitive",
            "post_door_mixed_w_guard_candidate_rule": (
                "first_observation_has_positive_and_negative_clip_w"
            ),
            "post_door_mixed_w_guard_two_phase": True,
            "post_door_mixed_w_guard_discovery_submissions_retained": (
                "until_sixteenth_post_door_mixed_w_candidate"
            ),
            "post_door_mixed_w_guard_arms_after_unique_candidates": 16,
            "post_door_mixed_w_guard_suppresses_candidate_repeats": True,
            "post_door_readback_waits_for_guard_armed_marker": True,
            "post_door_mixed_w_guard_armed_marker": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp982_post_door_mixed_w_guard_armed.txt"
            ),
            "post_door_mixed_w_guard_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp982_post_door_mixed_w_guard.txt"
            ),
            "post_door_mixed_w_guard_before_backend_submit": True,
            "post_door_mixed_w_guard_release_default": False,
            "post_door_mixed_w_guard_diagnostic_submissions": 0,
            "initial_cabin_worldlit_unchanged": True,
            "same_side_exterior_worldlit_unchanged": True,
            "terrain_environment_routes_unchanged": True,
            "rendering_behavior_changed": True,
            "physical_hardware_target": False,
            "orthographic_terrain_guard_enabled": False,
            "perspective_worldlit_census_enabled": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-982 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-982 retains accepted terrain blend layer ordinal three.\n"
            ),
            POST_DOOR_MIXED_W_GUARD_SENTINEL: (
                b"WP-982 suppresses only post-door perspective ordinary "
                b"WorldLit identities whose first clip-W census is mixed.\n"
            ),
        },
    )
    if result["work_package"] != "WP-982":
        raise AssertionError("WP-982 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-982 must preserve the accepted terrain mapper")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        POST_DOOR_MIXED_W_GUARD_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-982 required sentinels are missing")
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
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-982 inherited a prior causal or census diagnostic")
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
            "wp982-owned-goty-post-door-mixed-w-guard-rpcs3-v5"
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
