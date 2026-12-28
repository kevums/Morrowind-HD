#!/usr/bin/env python3
"""Stage the owner-only WP970 exact terrain-blend native RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp970-terrain-blend-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "9749fff576630f46dfba30b4405ad44c4e42578d5d1ee0254f55353051355b19"
LINKED_ELF_SHA256 = (
    "a37c140d3a5db12b776ffe25fe07242cf2b62e8137dab111b4e912cdf95d8537"
)
CONFIG_MARKER = "# WP-970 exact terrain-blend native RPCS3 diagnostic."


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
        work_package="WP-970",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-970 exact terrain blend native",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-969 accepted exact fail-closed terrain-blend boundary",
        source_checkpoint="81be911+WP970-terrain-blend-native",
        accepted_baseline_evidence=(
            "reports/runtime/wp969-terrain-blend-contract-rpcs3-0003"
        ),
        native_submission_enabled=True,
    )
    if result["work_package"] != "WP-970":
        raise AssertionError("WP-970 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-970 native terrain-blend submission is disabled")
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
            / "wp970-owned-goty-terrain-blend-native-rpcs3-v1"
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
