#!/usr/bin/env python3
"""Stage the owner-only WP983 post-door all-negative-W causal guard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp983-post-door-all-negative-w-guard-nativepack-v5/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "59522f062ac0ba8fcbbf24dea1c88e5ab38c85c17d356013e8ce2c55b43eb26d"
LINKED_ELF_SHA256 = (
    "e72b6bc1d82ff6a24960fcdf9a7a0ec9642392390da1c6cc491544dbd259f866"
)
CONFIG_MARKER = "# WP-983 post-door all-negative-W causal guard."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL = Path(
    "USRDIR/openmw/wp983-post-door-all-negative-w-guard.enabled"
)
POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL = Path(
    "USRDIR/openmw/wp983-post-door-all-negative-w-control.enabled"
)


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    mode: str,
    diagnostic_mode: str,
    force: bool,
    *,
    work_package: str = "WP-983",
    config_marker: str = CONFIG_MARKER,
    config_title: str | None = None,
    expected_eboot_sha256: str = EBOOT_SHA256,
    linked_elf_sha256: str = LINKED_ELF_SHA256,
    source_work_package: str = "WP-982 post-door mixed-W causal guard",
    source_checkpoint: str = "8f662ba+WP983-post-door-all-negative-w-guard",
    result_purpose: str | None = None,
    extra_result_metadata: dict[str, object] | None = None,
    additional_sentinel_files: dict[Path, bytes] | None = None,
) -> dict[str, object]:
    control = diagnostic_mode == "control"
    selected_sentinel = (
        POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL
        if control
        else POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL
    )
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        mode,
        force,
        work_package=work_package,
        config_marker=config_marker,
        config_title=config_title or (
            "OpenMW PS3 WP-983 post-door all-negative-W matched control"
            if control
            else "OpenMW PS3 WP-983 post-door all-negative-W causal guard"
        ),
        expected_eboot_sha256=expected_eboot_sha256,
        linked_elf_sha256=linked_elf_sha256,
        source_work_package=source_work_package,
        source_checkpoint=source_checkpoint,
        accepted_baseline_evidence=(
            "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002"
        ),
        result_purpose=result_purpose or (
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            + (
                "retaining the one all-negative-W identity and delaying readback "
                "until its first repeat as a matched no-suppression control"
                if control
                else "causally suppressing repeats of the one unique post-door "
                "perspective ordinary WorldLit identity whose referenced clip W "
                "values are all finite and negative"
            )
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "post_door_all_negative_w_guard_record_limit": 256,
            "post_door_all_negative_w_diagnostic_mode": diagnostic_mode,
            "post_door_camera_toggle_diagnostic_enabled": True,
            "post_door_camera_toggle_route": (
                "SDL controller right-stick -> ControllerManager -> A_TogglePOV"
            ),
            "post_door_camera_toggle_action_id": 30,
            "post_door_camera_toggle_delay_seconds": 1.0,
            "post_door_camera_toggle_hold_seconds": 0.2,
            "post_door_camera_toggle_cycles": 2,
            "post_door_camera_toggle_repeat_delay_seconds": 2.0,
            "post_door_camera_toggle_complete_marker": (
                "/dev_hdd0/tmp/openmw_ps3_wp983_camera_toggle_complete.txt"
            ),
            "post_door_readback_waits_for_camera_toggle_complete": True,
            "post_door_camera_toggle_same_binary_both_modes": True,
            "post_door_all_negative_w_guard_expected_initial_cabin_retentions": 7,
            "post_door_all_negative_w_guard_expected_unique_candidates": 1,
            "post_door_all_negative_w_guard_wp981_candidate_unique_ordinal": 48,
            "post_door_all_negative_w_guard_wp981_candidate_exterior_ordinal": 41,
            "post_door_all_negative_w_guard_wp981_candidate_vertices": 107,
            "post_door_all_negative_w_guard_wp981_candidate_indices": 372,
            "post_door_all_negative_w_guard_wp981_candidate_positive_w": 0,
            "post_door_all_negative_w_guard_wp981_candidate_negative_w": 372,
            "post_door_all_negative_w_guard_wp981_candidate_near_zero_w": 0,
            "post_door_all_negative_w_guard_phase_boundary": (
                "first new mesh_primitive identity after seven cabin identities"
            ),
            "post_door_all_negative_w_guard_unique_key": "phase_mesh_primitive",
            "post_door_all_negative_w_guard_candidate_rule": (
                "referenced_nonzero_positive_zero_negative_equals_referenced_"
                "near_zero_zero"
            ),
            "post_door_all_negative_w_guard_discovery_submission_retained": True,
            "post_door_all_negative_w_guard_arms_after_unique_candidates": 1,
            "post_door_all_negative_w_guard_suppresses_candidate_repeats": (
                not control
            ),
            "post_door_all_negative_w_control_retains_candidate_repeats": control,
            "post_door_readback_waits_for_guard_armed_marker": True,
            "post_door_all_negative_w_guard_armed_marker": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp983_post_door_all_negative_w_guard_armed.txt"
            ),
            "post_door_all_negative_w_guard_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp983_post_door_all_negative_w_guard.txt"
            ),
            "post_door_all_negative_w_guard_before_backend_submit": True,
            "post_door_all_negative_w_guard_release_default": False,
            "post_door_all_negative_w_guard_diagnostic_submissions": 0,
            "initial_cabin_worldlit_unchanged": True,
            "mixed_w_exterior_worldlit_unchanged": True,
            "positive_w_exterior_worldlit_unchanged": True,
            "terrain_environment_routes_unchanged": True,
            "rendering_behavior_changed": not control,
            "physical_hardware_target": False,
            "orthographic_terrain_guard_enabled": False,
            "perspective_worldlit_census_enabled": False,
            "post_door_mixed_w_guard_enabled": False,
            **(extra_result_metadata or {}),
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-983 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-983 retains accepted terrain blend layer ordinal three.\n"
            ),
            selected_sentinel: (
                b"WP-983 retains the all-negative-W identity and delays the "
                b"matched control readback until its first repeat.\n"
                if control
                else b"WP-983 suppresses repeats of only the post-door perspective "
                b"ordinary WorldLit identity whose referenced clip W is all "
                b"finite and negative.\n"
            ),
            **(additional_sentinel_files or {}),
        },
    )
    if result["work_package"] != work_package:
        raise AssertionError(f"{work_package} stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-983 must preserve the accepted terrain mapper")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        selected_sentinel.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-983 required sentinels are missing")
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
        (
            POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL.name
            if control
            else POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL.name
        ),
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-983 inherited a prior causal or census diagnostic")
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
    parser.add_argument(
        "--diagnostic-mode", choices=("control", "guard"), default="guard"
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
            "wp983-owned-goty-post-door-all-negative-w-"
            f"{args.diagnostic_mode}-rpcs3-v5"
        ),
        args.data_root,
        args.profile,
        args.reference_audit,
        args.mode,
        args.diagnostic_mode,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
