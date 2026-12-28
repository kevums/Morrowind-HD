#!/usr/bin/env python3
"""Stage the owner-only WP995 supported-camera sky-bin override census."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp995-sky-bin-override-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "b532a8a5bf99c5c201035a29cf520186540c72a4f8a33e6286f279ab0d50b65e"
LINKED_ELF_SHA256 = (
    "f318749ec913af76752f44ce7797a12502148a466fa47bd5fe7e7d904be92d98"
)
CONFIG_MARKER = "# WP-995 supported-camera sky-bin override census."
SECOND_LAYER_SENTINEL = Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled")
THIRD_LAYER_SENTINEL = Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled")
ENVIRONMENT_CENSUS_SENTINEL = Path("USRDIR/openmw/wp967-environment-census.enabled")
SKY_BIN_OVERRIDE_SENTINEL = Path("USRDIR/openmw/wp995-sky-bin-override.enabled")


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
        work_package="WP-995",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-995 supported-camera sky-bin override census",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-994 repaired PS3 compound queries and placement",
        source_checkpoint="537e2a2+WP995-sky-bin-override-census",
        accepted_baseline_evidence="reports/runtime/wp994-compound-dbvt-rpcs3-0001",
        result_purpose=(
            "force inherited sky child materials into the existing native sky "
            "render bin only under a diagnostic sentinel, then identify the "
            "first extraction or resource-lowering rejection from the repaired "
            "shipwreck camera"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "terrain_blend_third_layer_selected": True,
            "terrain_blend_fourth_layer_selected": False,
            "terrain_blend_expected_leaves": 33,
            "terrain_blend_expected_bridge_rejections": 0,
            "terrain_blend_expected_program_rejections": 0,
            "sky_bin_override_target_cell": [16, 4],
            "sky_bin_override_supported_placement_required": True,
            "sky_bin_override_release_default": False,
            "sky_bin_override_uses_override_renderbin_details": True,
            "sky_bin_override_mutates_owner_content": False,
            "sky_bin_override_mutates_camera_or_collision": False,
            "sky_bin_override_expected_first_result": "observe_not_assume",
            "wp994_compound_dbvt_bypass_retained": True,
            "rendering_behavior_changed": True,
            "player_placement_algorithm_changed": False,
            "collision_behavior_changed": True,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            SECOND_LAYER_SENTINEL: b"WP-995 retains accepted terrain blend layer ordinal two.\n",
            THIRD_LAYER_SENTINEL: b"WP-995 retains accepted terrain blend layer ordinal three.\n",
            ENVIRONMENT_CENSUS_SENTINEL: (
                b"WP-995 enables the existing sky and terrain route census.\n"
            ),
            SKY_BIN_OVERRIDE_SENTINEL: (
                b"WP-995 forces inherited sky children into the native sky bin "
                b"for observation only.\n"
            ),
        },
    )
    if result["work_package"] != "WP-995":
        raise AssertionError("WP-995 stage identity drifted")
    required = {
        SECOND_LAYER_SENTINEL.name,
        THIRD_LAYER_SENTINEL.name,
        SKY_BIN_OVERRIDE_SENTINEL.name,
        "wp967-environment-census.enabled",
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-995 required census sentinels are missing")
    prohibited = {
        "wp981-perspective-worldlit-census.enabled",
        "wp982-post-door-mixed-w-guard.enabled",
        "wp983-post-door-all-negative-w-guard.enabled",
        "wp984-matrix-convention-anchor.enabled",
        "wp985-contribution-atlas.enabled",
        "wp986-identity-overlay.enabled",
        "wp987-dominant-shape-control.enabled",
        "wp987-dominant-shape-suppression.enabled",
        "wp990-vertical-placement-trace.enabled",
        "wp992-collision-query-trace.enabled",
        "wp993-compound-child-trace.enabled",
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-995 inherited a prior causal diagnostic sentinel")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--mode", choices=stage_wp969.ROUTE_MODES, default="combined")
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root
        or (ROOT / "artifacts/diagnostics/wp995-owned-goty-sky-bin-rpcs3-v1"),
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
