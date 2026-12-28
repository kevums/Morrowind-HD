#!/usr/bin/env python3
"""Stage the bounded owner-only WP971 ordinary-geometry RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp971-ordinary-geometry-boundary-nativepack-v4/EBOOT.BIN"
)
EBOOT_SHA256 = "4b8065081ed0509bfd00abcee3ffe5b47fbc7c5dc6791a248579521bc7939abc"
LINKED_ELF_SHA256 = (
    "9616f53ca79695ef60aac41c6fca29760866147ccbd59c5be6bf5ea9187ecbf4"
)
CONFIG_MARKER = "# WP-971 bounded ordinary-geometry boundary RPCS3 diagnostic."
GEOMETRY_BOUNDARY_SENTINEL = Path(
    "USRDIR/openmw/wp971-ordinary-geometry-boundary.enabled"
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
        work_package="WP-971",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-971 ordinary geometry boundary",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-970 accepted exact terrain-blend native submission",
        source_checkpoint="1994b6c+WP971-ordinary-geometry-boundary",
        accepted_baseline_evidence=(
            "reports/runtime/wp970-terrain-blend-native-rpcs3-0001"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "ordinary_geometry_boundary_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp971_ordinary_geometry_boundary.txt"
            ),
            "ordinary_geometry_unique_draw_limit": 128,
            "ordinary_geometry_key": "mesh_primitive_traversal",
            "ordinary_geometry_object_bounds": True,
            "ordinary_geometry_index_bounds": True,
            "ordinary_geometry_clip_bounds": True,
            "ordinary_geometry_ndc_bounds": True,
            "ordinary_geometry_perspective_w_census": True,
            "ordinary_geometry_full_projection_model_view_mvp": True,
            "ordinary_geometry_rsx_upload_offsets": True,
            "ordinary_geometry_rsx_draw_range": True,
            "release_default": False,
        },
        additional_sentinel_files={
            GEOMETRY_BOUNDARY_SENTINEL: (
                b"WP-971 bounded ordinary geometry/index/transform/RSX trace.\n"
            ),
        },
    )
    if result["work_package"] != "WP-971":
        raise AssertionError("WP-971 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-971 must preserve WP-970 terrain submission")
    if "wp971-ordinary-geometry-boundary.enabled" not in result["enabled_sentinels"]:
        raise AssertionError("WP-971 geometry boundary sentinel is missing")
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
            / "wp971-owned-goty-ordinary-geometry-boundary-rpcs3-v1"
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
