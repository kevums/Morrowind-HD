#!/usr/bin/env python3
"""Stage the owner-only WP984 additive matrix-convention anchor."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_post_door_all_negative_w_guard_rpcs3_wp983 as stage_wp983


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp984-matrix-convention-anchor-nativepack-v1/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "bfcc2bf010a7c2cacd30551452dd3a0c740435053e3a7b2caf3078351eb6d5a9"
LINKED_ELF_SHA256 = (
    "dd8cfa07d66c5712c105178fbcca0c2efb60c34f949915aa424ef20f185f54d3"
)
CONFIG_MARKER = "# WP-984 additive native matrix-convention anchor."
MATRIX_ANCHOR_SENTINEL = Path(
    "USRDIR/openmw/wp984-matrix-convention-anchor.enabled"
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
        work_package="WP-984",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-984 additive matrix-convention anchor",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-983 all-negative-W matched control",
        source_checkpoint="a5ce635+WP984-matrix-convention-anchor",
        result_purpose=(
            "preserve the ordinary owner-only cabin-door route while adding an "
            "RSX-rasterized asymmetric anchor through the production WorldLit "
            "vertex program; distinguish P*M, M*P, transpose(P*M), and "
            "transpose(M*P) without changing release rendering"
        ),
        extra_result_metadata={
            "matrix_convention_anchor_enabled": True,
            "matrix_convention_anchor_additive": True,
            "matrix_convention_anchor_source_draw_submitted_first": True,
            "matrix_convention_anchor_release_default": False,
            "matrix_convention_anchor_vertex_program": "world_lit",
            "matrix_convention_anchor_fragment_program": (
                "diagnostic_constant_magenta"
            ),
            "matrix_convention_anchor_vertices": 3,
            "matrix_convention_anchor_depth_test": False,
            "matrix_convention_anchor_depth_write": False,
            "matrix_convention_anchor_cull": "none",
            "matrix_convention_anchor_expected_order": (
                "projection_times_model_view"
            ),
            "matrix_convention_anchor_model_view": [
                0.675, -0.781, 0.0, 0.287,
                0.707, 0.440, 0.0, -0.114,
                0.0, 0.0, 1.0, 0.0,
                0.0, 0.0, 0.0, 1.0,
            ],
            "matrix_convention_anchor_projection": [
                0.965, -0.209, 0.0, -0.423,
                0.030, 0.870, 0.0, 0.531,
                0.0, 0.0, 0.386, 0.068,
                0.593, 0.511, 0.0, 1.0,
            ],
            "matrix_convention_anchor_candidate_regions": {
                "projection_times_model_view": "upper_center",
                "model_view_times_projection": "lower_left",
                "transpose_projection_times_model_view": "lower_right",
                "transpose_model_view_times_projection": "upper_right",
            },
            "matrix_convention_anchor_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp984_matrix_convention_anchor.txt"
            ),
            "production_rendering_behavior_changed": False,
            "rendering_behavior_changed": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            MATRIX_ANCHOR_SENTINEL: (
                b"WP-984 adds an asymmetric WorldLit RSX matrix anchor after "
                b"each qualifying ordinary source draw. Release default is off.\n"
            ),
        },
    )
    required = {
        stage_wp983.SECOND_LAYER_SENTINEL.name,
        stage_wp983.THIRD_LAYER_SENTINEL.name,
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL.name,
        MATRIX_ANCHOR_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-984 required sentinels are missing")
    if stage_wp983.POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL.name in result[
        "enabled_sentinels"
    ]:
        raise AssertionError("WP-984 must retain, not suppress, ordinary geometry")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp983.stage_wp895.DEFAULT_SOURCE_STAGE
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
            "wp984-owned-goty-matrix-convention-anchor-rpcs3-v1"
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
