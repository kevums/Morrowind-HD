#!/usr/bin/env python3
"""Stage the owner-only WP976 second terrain-blend layer diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp976-terrain-blend-second-layer-nativepack-v1/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "1ca9337d7d6254f666972ff6dcae6e209cdab30cc29e5e6a20a1ad569f656423"
LINKED_ELF_SHA256 = (
    "5a0af58b1a4b49cc91225cbc212eabd151a981a26c379de2235afdadcfc93270"
)
CONFIG_MARKER = "# WP-976 second terrain-blend layer diagnostic."
SECOND_LAYER_SENTINEL = Path(
    "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"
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
        work_package="WP-976",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-976 terrain blend second layer",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-975 accepted exact writeNormals color alias",
        source_checkpoint="5b0e905+WP976-terrain-blend-second-layer",
        accepted_baseline_evidence=(
            "reports/runtime/wp975-terrain-blend-write-normals-rpcs3-0001"
        ),
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "retaining the exact terrain base and first blend layer while "
            "exposing only blend layer ordinal two to the reviewed finite "
            "TerrainBlend resource and RSX contract"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2],
            "terrain_blend_second_layer_selected": True,
            "terrain_blend_deeper_layers_fail_closed": True,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 2,
            "terrain_blend_expected_program_rejections": 0,
            "terrain_blend_expected_resource_submissions": 31,
            "terrain_blend_expected_rsx_submissions": 31,
            "terrain_blend_second_layer_release_default": False,
            "terrain_blend_other_layers_unchanged": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: (
                b"WP-976 exposes only terrain blend layer ordinal two; "
                b"deeper layers remain fail-closed.\n"
            ),
        },
    )
    if result["work_package"] != "WP-976":
        raise AssertionError("WP-976 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-976 must preserve WP-970 terrain submission")
    if SECOND_LAYER_SENTINEL.name not in result["enabled_sentinels"]:
        raise AssertionError("WP-976 second-layer sentinel is missing")
    prohibited = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
        "wp974-terrain-blend-rejection-census.enabled",
        "wp975-terrain-blend-write-normals.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-976 inherited an unrelated diagnostic")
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
            "wp976-owned-goty-terrain-blend-second-layer-rpcs3-v1"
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
