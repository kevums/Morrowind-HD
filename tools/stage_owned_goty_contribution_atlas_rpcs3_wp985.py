#!/usr/bin/env python3
"""Stage the owner-only WP985 source contribution atlas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_post_door_all_negative_w_guard_rpcs3_wp983 as stage_wp983


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp985-contribution-atlas-nativepack-v3/EBOOT.BIN"
)
EBOOT_SHA256 = "11f1d372e54ee814afb59bc5d554c1e23d94a4600e4c49fc47ccf1fa84472b0c"
LINKED_ELF_SHA256 = (
    "e8f9498e3ae406653dd95a6e71b034d11fe8da754305f1f107e17fb15026bfd9"
)
CONFIG_MARKER = "# WP-985 production-WorldLit source contribution atlas."
CONTRIBUTION_ATLAS_SENTINEL = Path(
    "USRDIR/openmw/wp985-contribution-atlas.enabled"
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
        work_package="WP-985",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-985 source contribution atlas",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-985 v2 one-shot contribution atlas",
        source_checkpoint="c18e1d4+WP985-atlas-replay",
        result_purpose=(
            "retain the ordinary owner-only cabin-door frame, then re-rasterize "
            "each current perspective WorldLit source identity through its exact "
            "geometry, index, and MVP path into one non-overlapping magenta tile; "
            "replay atlas epochs until door readback captures the final epoch; "
            "compare native tile pixels with CPU homogeneous clipping"
        ),
        extra_result_metadata={
            "contribution_atlas_enabled": True,
            "contribution_atlas_release_default": False,
            "contribution_atlas_source_draws_submitted_first": True,
            "contribution_atlas_vertex_program": "world_lit",
            "contribution_atlas_fragment_program": (
                "diagnostic_constant_magenta"
            ),
            "contribution_atlas_source_geometry_reused": True,
            "contribution_atlas_source_indices_reused": True,
            "contribution_atlas_source_mvp_reused": True,
            "contribution_atlas_depth_test": False,
            "contribution_atlas_depth_write": False,
            "contribution_atlas_cull": "none",
            "contribution_atlas_columns": 8,
            "contribution_atlas_rows": 8,
            "contribution_atlas_tile_width": 160,
            "contribution_atlas_tile_height": 90,
            "contribution_atlas_maximum_entries": 64,
            "contribution_atlas_minimum_entries": 10,
            "contribution_atlas_overflow_fails_closed": True,
            "contribution_atlas_replays_until_door_readback": True,
            "contribution_atlas_epoch_traced_end_to_end": True,
            "contribution_atlas_raster_y": (
                "frame_height_minus_viewport_y_minus_viewport_height"
            ),
            "contribution_atlas_waits_for_camera_toggle_complete": True,
            "post_door_readback_waits_for_contribution_atlas": True,
            "contribution_atlas_cpu_clip_planes": [
                "left", "right", "bottom", "top", "near", "far"
            ],
            "contribution_atlas_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp985_contribution_atlas.txt"
            ),
            "contribution_atlas_ready_marker": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp985_contribution_atlas_ready.txt"
            ),
            "matrix_convention_anchor_enabled": False,
            "production_rendering_behavior_changed": False,
            "rendering_behavior_changed": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            CONTRIBUTION_ATLAS_SENTINEL: (
                b"WP-985 re-rasterizes each current perspective WorldLit source "
                b"identity into a non-overlapping tile after normal submission "
                b"and replays epochs until the door readback is captured. "
                b"Release default is off.\n"
            ),
        },
    )
    required = {
        stage_wp983.SECOND_LAYER_SENTINEL.name,
        stage_wp983.THIRD_LAYER_SENTINEL.name,
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL.name,
        CONTRIBUTION_ATLAS_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-985 required sentinels are missing")
    prohibited = {
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL.name,
        "wp984-matrix-convention-anchor.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-985 must isolate the atlas and retain source draws")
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
        "--output-root",
        type=Path,
        default=ROOT / (
            "artifacts/diagnostics/"
            "wp985-owned-goty-contribution-atlas-rpcs3-v3"
        ),
    )
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument(
        "--profile", type=Path, default=stage_wp983.stage_wp895.DEFAULT_PROFILE
    )
    parser.add_argument(
        "--reference-audit",
        type=Path,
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
