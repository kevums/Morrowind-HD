#!/usr/bin/env python3
"""Stage the owner-only WP974 terrain-blend rejection census diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp974-terrain-blend-rejection-census-nativepack-v3/EBOOT.BIN"
)
EBOOT_SHA256 = "9824bcf39cebffb06e6af148f1c0b15d2e445eb59acc9f8853e8338b4134f69d"
LINKED_ELF_SHA256 = (
    "a00a8eabcd666933874f204013a62b615debdbb14cf3538f348dada5bc1b17ac"
)
CONFIG_MARKER = "# WP-974 terrain-blend rejection census RPCS3 diagnostic."
CENSUS_SENTINEL = Path(
    "USRDIR/openmw/wp974-terrain-blend-rejection-census.enabled"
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
        work_package="WP-974",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-974 terrain blend rejection census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package=(
            "WP-973 accepted negative unmatched-orthographic causal A/B"
        ),
        source_checkpoint=(
            "a31a95b+WP974-terrain-blend-rejection-census"
        ),
        accepted_baseline_evidence=(
            "reports/runtime/wp970-terrain-blend-native-rpcs3-0001"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_rejection_census_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp974_terrain_blend_rejection_census.txt"
            ),
            "terrain_blend_bridge_rejection_marker": (
                "OPENMW_PS3_WP974_TERRAIN_BLEND_BRIDGE_REJECTION"
            ),
            "terrain_blend_program_rejection_marker": (
                "OPENMW_PS3_WP974_TERRAIN_BLEND_PROGRAM_REJECTION"
            ),
            "terrain_blend_bridge_rejection_limit": 64,
            "terrain_blend_program_rejection_limit": 64,
            "terrain_blend_expected_bridge_rejections": 17,
            "terrain_blend_expected_program_rejections": 1,
            "terrain_blend_census_diagnostic_submissions": 0,
            "terrain_blend_census_release_default": False,
        },
        additional_sentinel_files={
            CENSUS_SENTINEL: (
                b"WP-974 records bounded exact terrain-blend bridge and "
                b"finite-mapper rejection state without submitting rejected "
                b"draws.\n"
            ),
        },
    )
    if result["work_package"] != "WP-974":
        raise AssertionError("WP-974 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-974 must preserve WP-970 terrain submission")
    if CENSUS_SENTINEL.name not in result["enabled_sentinels"]:
        raise AssertionError("WP-974 census sentinel is missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-974 inherited an unrelated geometry diagnostic")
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
            / "wp974-owned-goty-terrain-blend-rejection-census-rpcs3-v3"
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
