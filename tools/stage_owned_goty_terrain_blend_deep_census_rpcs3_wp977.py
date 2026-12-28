#!/usr/bin/env python3
"""Stage the owner-only WP977 remaining terrain-blend census."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp977-terrain-blend-deep-census-nativepack-v1/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "7460051a3e7eef4fad6edf3596334f1bec973f713ca45a7a6d96663f60551fb9"
LINKED_ELF_SHA256 = (
    "1e9ead233d0a76014167620c3d729f40d80baa527b661363b5f512d31f90919a"
)
CONFIG_MARKER = "# WP-977 remaining terrain-blend census."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
DEEP_CENSUS_SENTINEL = Path(
    "USRDIR/openmw/wp977-terrain-blend-deep-census.enabled"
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
        work_package="WP-977",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-977 terrain blend deep census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-976 accepted second terrain-blend layer",
        source_checkpoint="ddf3ae1+WP977-terrain-blend-deep-census",
        accepted_baseline_evidence=(
            "reports/runtime/wp976-terrain-blend-second-layer-rpcs3-0001"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "retaining exact terrain blend ordinals one and two while "
            "recording the ordinal, shader, mesh, diffuse texture, and blend "
            "map identity of the two deeper fail-closed leaves"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2],
            "terrain_blend_deeper_layers_fail_closed": True,
            "terrain_blend_deep_census_expected_records": 2,
            "terrain_blend_deep_census_diagnostic_submissions": 0,
            "terrain_blend_deep_census_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp977_terrain_blend_deep_census.txt"
            ),
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 2,
            "terrain_blend_expected_program_rejections": 0,
            "terrain_blend_expected_resource_submissions": 31,
            "terrain_blend_expected_rsx_submissions": 31,
            "terrain_blend_deep_census_release_default": False,
            "terrain_blend_other_layers_unchanged": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-977 retains accepted terrain blend layer ordinal two.\n"
            ),
            DEEP_CENSUS_SENTINEL: (
                b"WP-977 observes the two remaining deeper terrain blend "
                b"rejections without submitting them.\n"
            ),
        },
    )
    if result["work_package"] != "WP-977":
        raise AssertionError("WP-977 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-977 must preserve WP-970 terrain submission")
    required = {SECOND_LAYER_SENTINEL.name, DEEP_CENSUS_SENTINEL.name}
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-977 terrain sentinels are missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
        "wp975-terrain-blend-write-normals.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-977 inherited an unrelated diagnostic")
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
            "wp977-owned-goty-terrain-blend-deep-census-rpcs3-v1"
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
