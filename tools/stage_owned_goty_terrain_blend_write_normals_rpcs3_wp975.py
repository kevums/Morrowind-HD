#!/usr/bin/env python3
"""Stage the owner-only WP975 terrain-blend writeNormals alias diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp975-terrain-blend-write-normals-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "a0b2c39701eea25aa4f8647148a409de30f2d356470eddc9c6db645650f5b490"
LINKED_ELF_SHA256 = (
    "44f61a8dc41ef95f6d7c05c3d797c1116030d6b2e63073dce80b33670b9d15a1"
)
ALIAS_SHA256 = "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"
CONFIG_MARKER = "# WP-975 exact terrain-blend writeNormals alias diagnostic."
WRITE_NORMALS_SENTINEL = Path(
    "USRDIR/openmw/wp975-terrain-blend-write-normals.enabled"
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
        work_package="WP-975",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-975 terrain blend writeNormals alias",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-974 accepted exact terrain-blend rejection census",
        source_checkpoint="c7b7b8f+WP975-terrain-blend-write-normals",
        accepted_baseline_evidence=(
            "reports/runtime/wp974-terrain-blend-rejection-census-rpcs3-0002"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_write_normals_alias_sha256": ALIAS_SHA256,
            "terrain_blend_write_normals": True,
            "terrain_blend_write_normals_color_path_equivalent": True,
            "terrain_blend_normal_mrt_published": False,
            "terrain_blend_expected_bridge_rejections": 17,
            "terrain_blend_expected_program_rejections": 0,
            "terrain_blend_expected_resource_submissions": 16,
            "terrain_blend_expected_rsx_submissions": 16,
            "terrain_blend_write_normals_release_default": False,
        },
        additional_sentinel_files={
            WRITE_NORMALS_SENTINEL: (
                b"WP-975 maps only the captured writeNormals=1 hash to the "
                b"reviewed TerrainBlend color path; native normal MRT output "
                b"remains unpublished.\n"
            ),
        },
    )
    if result["work_package"] != "WP-975":
        raise AssertionError("WP-975 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-975 must preserve WP-970 terrain submission")
    if WRITE_NORMALS_SENTINEL.name not in result["enabled_sentinels"]:
        raise AssertionError("WP-975 writeNormals sentinel is missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-975 inherited an unrelated diagnostic")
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
            "wp975-owned-goty-terrain-blend-write-normals-rpcs3-v1"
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
