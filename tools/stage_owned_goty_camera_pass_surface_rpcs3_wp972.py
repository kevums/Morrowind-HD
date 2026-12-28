#!/usr/bin/env python3
"""Stage the owner-only WP972 camera/pass/surface RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp972-camera-pass-surface-nativepack-v3/EBOOT.BIN"
)
EBOOT_SHA256 = "7bf06c64c3c2a5bd2a825cea2cf6cbd964207e078ee2b72d508d6a1d9bbd0d18"
LINKED_ELF_SHA256 = (
    "b7c6fab049e65967b80c0b16f73d0e0f0491ea61bb44c87f5aa2448ca8f88005"
)
CONFIG_MARKER = "# WP-972 camera/pass/frame-graph/RSX-surface RPCS3 diagnostic."
GEOMETRY_BOUNDARY_SENTINEL = Path(
    "USRDIR/openmw/wp971-ordinary-geometry-boundary.enabled"
)
CAMERA_PASS_SURFACE_SENTINEL = Path(
    "USRDIR/openmw/wp972-camera-pass-surface.enabled"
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
        work_package="WP-972",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-972 camera pass surface",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package=(
            "WP-971 accepted bounded ordinary-geometry camera-pass isolation"
        ),
        source_checkpoint="c966510+WP972-camera-pass-surface",
        accepted_baseline_evidence=(
            "reports/runtime/wp971-ordinary-geometry-boundary-rpcs3-0006"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "ordinary_geometry_boundary_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp971_ordinary_geometry_boundary.txt"
            ),
            "ordinary_geometry_unique_draw_limit": 128,
            "camera_pass_bridge_trace": "OPENMW_PS3_WP972_BRIDGE_DRAW",
            "camera_pass_bridge_unique_draw_limit": 128,
            "camera_classification": "projection_15_zero_is_perspective",
            "finite_program_original_and_selected_logged": True,
            "cascade_match_peek_updates_statistics": False,
            "frame_graph_trace": "OPENMW_PS3_WP972_FRAMEGRAPH",
            "backend_shadow_trace": "OPENMW_PS3_WP972_BACKEND_SHADOW",
            "rsx_surface_trace": "OPENMW_PS3_WP972_RSX_WORLD_DRAW",
            "rsx_surface_unique_draw_limit": 128,
            "release_default": False,
        },
        additional_sentinel_files={
            GEOMETRY_BOUNDARY_SENTINEL: (
                b"WP-972 retains the bounded WP-971 ordinary geometry trace.\n"
            ),
            CAMERA_PASS_SURFACE_SENTINEL: (
                b"WP-972 traces camera, finite program, frame graph, and "
                b"active RSX surfaces without changing render behavior.\n"
            ),
        },
    )
    if result["work_package"] != "WP-972":
        raise AssertionError("WP-972 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-972 must preserve WP-970 terrain submission")
    expected = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
    }
    if not expected.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-972 diagnostic sentinels are missing")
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
            / "artifacts/diagnostics"
            / "wp972-owned-goty-camera-pass-surface-rpcs3-v3"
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
