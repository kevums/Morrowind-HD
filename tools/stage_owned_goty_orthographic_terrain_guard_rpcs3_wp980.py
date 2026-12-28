#!/usr/bin/env python3
"""Stage the owner-only WP980 orthographic terrain causal guard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp980-orthographic-terrain-guard-nativepack-v1/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "adf76e2f5e7338e92e2951a9b20fc085e302fab44d15b6e7b0eb4c168728b324"
LINKED_ELF_SHA256 = (
    "0199c6a7d3b3a556d9b7770a89d8bfaf64a227d0ae3fdc21e653d20c8210e32b"
)
CONFIG_MARKER = "# WP-980 orthographic terrain causal guard."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
)
THIRD_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"
)
ORTHOGRAPHIC_TERRAIN_GUARD_SENTINEL = Path(
    "USRDIR/openmw/wp980-orthographic-terrain-guard.enabled"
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
        work_package="WP-980",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-980 orthographic terrain guard",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-979 accepted environment transform census",
        source_checkpoint="646e8e2+WP980-orthographic-terrain-guard",
        accepted_baseline_evidence=(
            "reports/runtime/wp979-environment-transform-census-rpcs3-0003"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "causally suppressing only orthographic TerrainBase and "
            "TerrainBlend submissions before the native backend while "
            "retaining every perspective environment and ordinary WorldLit draw"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "orthographic_terrain_guard_expected_unique_decisions": 104,
            "orthographic_terrain_guard_expected_suppressions": 98,
            "orthographic_terrain_guard_expected_base_suppressions": 32,
            "orthographic_terrain_guard_expected_blend_suppressions": 66,
            "orthographic_terrain_guard_expected_perspective_retentions": 6,
            "orthographic_terrain_guard_expected_perspective_base_retentions": 6,
            "orthographic_terrain_guard_expected_perspective_blend_retentions": 0,
            "orthographic_terrain_guard_record_limit": 256,
            "orthographic_terrain_guard_diagnostic_submissions": 0,
            "orthographic_terrain_guard_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp980_orthographic_terrain_guard.txt"
            ),
            "orthographic_terrain_guard_release_default": False,
            "ordinary_worldlit_unchanged": True,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-980 retains accepted terrain blend layer ordinal two.\n"
            ),
            THIRD_LAYER_SENTINEL: (
                b"WP-980 retains accepted terrain blend layer ordinal three.\n"
            ),
            ORTHOGRAPHIC_TERRAIN_GUARD_SENTINEL: (
                b"WP-980 suppresses only orthographic terrain submissions "
                b"before the native backend for an RPCS3-only causal test.\n"
            ),
        },
    )
    if result["work_package"] != "WP-980":
        raise AssertionError("WP-980 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-980 must preserve the finite terrain mapper")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        ORTHOGRAPHIC_TERRAIN_GUARD_SENTINEL.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-980 required sentinels are missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
        "wp975-terrain-blend-write-normals.enabled",
        "wp977-terrain-blend-deep-census.enabled",
        "wp979-environment-transform-census.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-980 inherited an unrelated diagnostic")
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
            "wp980-owned-goty-orthographic-terrain-guard-rpcs3-v1"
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
