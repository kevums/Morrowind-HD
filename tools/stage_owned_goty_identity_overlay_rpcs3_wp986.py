#!/usr/bin/env python3
"""Stage the owner-only WP986 full-frame source identity overlay."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_post_door_all_negative_w_guard_rpcs3_wp983 as stage_wp983


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp986-identity-overlay-nativepack-v3/EBOOT.BIN"
)
EBOOT_SHA256 = "b5f8272cd844f303aefd8e1f113c201b8f3bd1cf4eabaf00d210a9e103ab357f"
LINKED_ELF_SHA256 = (
    "3c82ea49532a087a3c94a7d88465ce4516749ede575e5e086cdb4d4c0ef91724"
)
CONFIG_MARKER = "# WP-986 eight-source full-frame identity overlay."
IDENTITY_OVERLAY_SENTINEL = Path(
    "USRDIR/openmw/wp986-identity-overlay.enabled"
)
TARGET_SIGNATURES = [
    {"vertices": 129, "triangles": 183, "occurrence": 0, "expected_occurrences": 1, "color": "red"},
    {"vertices": 175, "triangles": 296, "occurrence": 0, "expected_occurrences": 2, "color": "green"},
    {"vertices": 32, "triangles": 32, "occurrence": 0, "expected_occurrences": 1, "color": "blue"},
    {"vertices": 134, "triangles": 180, "occurrence": 0, "expected_occurrences": 1, "color": "yellow"},
    {"vertices": 3004, "triangles": 2509, "occurrence": 0, "expected_occurrences": 1, "color": "cyan"},
    {"vertices": 8, "triangles": 4, "occurrence": 1, "expected_occurrences": 2, "color": "magenta"},
    {"vertices": 175, "triangles": 296, "occurrence": 1, "expected_occurrences": 2, "color": "white"},
    {"vertices": 932, "triangles": 987, "occurrence": 0, "expected_occurrences": 1, "color": "orange"},
]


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
    result = stage_wp983.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        mode,
        "control",
        force,
        work_package="WP-986",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-986 full-frame source identity overlay",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-985 v3 accepted contribution atlas",
        source_checkpoint="85d60e9+WP986-identity-overlay",
        result_purpose=(
            "retain the ordinary owner-only cabin-door frame, fail-closed match "
            "the eight highest accepted WP985 source signatures, and re-submit "
            "them at their original viewport, scissor, transform, and depth-test "
            "state with unique constant colors in one full-frame capture"
        ),
        extra_result_metadata={
            "identity_overlay_enabled": True,
            "identity_overlay_release_default": False,
            "identity_overlay_source_draws_submitted_first": True,
            "identity_overlay_vertex_program": "world_lit",
            "identity_overlay_fragment_program": "diagnostic_constant_color",
            "identity_overlay_palette": [
                "red", "green", "blue", "yellow",
                "cyan", "magenta", "white", "orange",
            ],
            "identity_overlay_target_signatures": TARGET_SIGNATURES,
            "identity_overlay_target_count": 8,
            "identity_overlay_selection_key": "vertices_triangles_occurrence",
            "identity_overlay_fail_closed_on_signature_mismatch": True,
            "identity_overlay_source_geometry_reused": True,
            "identity_overlay_source_indices_reused": True,
            "identity_overlay_source_mvp_reused": True,
            "identity_overlay_source_viewport_reused": True,
            "identity_overlay_source_scissor_reused": True,
            "identity_overlay_source_depth_test_reused": True,
            "identity_overlay_source_cull_reused": True,
            "identity_overlay_depth_compare": "less_equal",
            "identity_overlay_depth_write": False,
            "identity_overlay_blend": False,
            "identity_overlay_alpha_test": False,
            "identity_overlay_replays_until_door_readback": True,
            "identity_overlay_epoch_traced_end_to_end": True,
            "identity_overlay_waits_for_camera_toggle_complete": True,
            "post_door_readback_waits_for_identity_overlay": True,
            "identity_overlay_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp986_identity_overlay.txt"
            ),
            "identity_overlay_ready_marker": (
                "/dev_hdd0/tmp/openmw_ps3_wp986_identity_overlay_ready.txt"
            ),
            "matrix_convention_anchor_enabled": False,
            "contribution_atlas_enabled": False,
            "production_rendering_behavior_changed": False,
            "rendering_behavior_changed": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            IDENTITY_OVERLAY_SENTINEL: (
                b"WP-986 overlays eight hash-pinned WP985 source signatures "
                b"with unique full-frame colors after normal submission and "
                b"replays complete epochs until door readback. Release default "
                b"is off.\n"
            ),
        },
    )
    required = {
        stage_wp983.SECOND_LAYER_SENTINEL.name,
        stage_wp983.THIRD_LAYER_SENTINEL.name,
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL.name,
        IDENTITY_OVERLAY_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-986 required sentinels are missing")
    prohibited = {
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL.name,
        "wp984-matrix-convention-anchor.enabled",
        "wp985-contribution-atlas.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-986 must isolate the identity overlay")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path,
        default=stage_wp983.stage_wp895.DEFAULT_SOURCE_STAGE,
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument(
        "--mode", choices=stage_wp983.stage_wp969.ROUTE_MODES, default="combined"
    )
    parser.add_argument(
        "--output-root", type=Path,
        default=ROOT / (
            "artifacts/diagnostics/wp986-owned-goty-identity-overlay-rpcs3-v3"
        ),
    )
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument(
        "--profile", type=Path, default=stage_wp983.stage_wp895.DEFAULT_PROFILE
    )
    parser.add_argument(
        "--reference-audit", type=Path,
        default=stage_wp983.stage_wp895.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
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
