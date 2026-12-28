#!/usr/bin/env python3
"""Stage the owner-only WP1020 exact cloud final-output capture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_cloud_contract_rpcs3_wp1003 as stage_wp1003
import stage_owned_goty_cloud_raster_candidates_rpcs3_wp1004 as stage_wp1004
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1020-cloud-final-output-nativepack-v2/EBOOT.BIN"
EBOOT_SHA256 = "ee00ec04ae9a656acf20fb25a893bb23a1744e2215734c03ebac0c0523fb2735"
LINKED_ELF_SHA256 = "efaa088623f71090ed5280f3ba10f4cfe52bf7a1c1cb7a0d19607f74ef3191b6"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1020-owned-goty-cloud-final-output-rpcs3-v2"
CONFIG_MARKER = "# WP-1020 exact cloud final-output capture."
FINAL_OUTPUT_SENTINEL = Path("USRDIR/openmw/wp1020-cloud-final-output.enabled")


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1020",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1020 exact cloud final output",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1019 aligned cloud fragment inputs",
        source_checkpoint="27384db+WP1020-cloud-final-output",
        accepted_baseline_evidence="reports/runtime/wp1019-cloud-fragment-inputs-rpcs3-0002",
        result_purpose=(
            "measure runtime textureWeight, opacity, exact final fragment "
            "alpha, and exact production sky_fpo RGB for one repaired cloud packet"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "terrain_blend_selected_layers": [1, 2, 3],
            "sky_native_program_expected": "sky",
            "sky_native_submissions_required": True,
            "cloud_contract_expected_pass": 2,
            "cloud_contract_one_shot": True,
            "cloud_raster_candidates_expected_pass": 2,
            "cloud_raster_candidates_one_shot": True,
            "late_cloud_depth_production_repair": True,
            "cloud_final_output_expected_pass": 2,
            "cloud_final_output_same_packet": True,
            "cloud_final_output_planes": [
                "texture_weight_opacity_final_alpha",
                "exact_production_sky_rgb",
                "blended_production",
            ],
            "cloud_final_output_depth": "enabled_lequal_write_disabled",
            "cloud_final_output_cull": "back",
            "cloud_final_output_scissor": "source_reasserted_after_fragment_and_texture",
            "cloud_final_output_blend": {
                "blended_production": "enabled",
                "parameter_and_exact_rgb_planes": "disabled",
            },
            "cloud_final_output_production_fragment": "sky_fpo",
            "diagnostic_draw_or_shader_sentinel_present": True,
            "production_behavior_changed": False,
            "diagnostic_behavior": "release_disabled_exact_cloud_final_output_capture",
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1020 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1020 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1020 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1020 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1020 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1020 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1020 retains cloud raster-candidate tracing.\n",
            FINAL_OUTPUT_SENTINEL: b"WP-1020 enables exact cloud final-output capture.\n",
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1020":
        raise AssertionError("WP-1020 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    required = {
        stage_wp1000.SECOND_LAYER_SENTINEL.name,
        stage_wp1000.THIRD_LAYER_SENTINEL.name,
        stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL.name,
        stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL.name,
        stage_wp1000.SKY_NATIVE_SENTINEL.name,
        stage_wp1003.CLOUD_CONTRACT_SENTINEL.name,
        stage_wp1004.RASTER_CANDIDATES_SENTINEL.name,
        FINAL_OUTPUT_SENTINEL.name,
        "wp967-route-sky.enabled",
        "wp967-route-terrain.enabled",
    }
    if not required.issubset(sentinels):
        raise AssertionError("WP-1020 required capture/tracing sentinels are missing")
    prohibited = {
        "wp1001-sky-pixel-ab.enabled",
        "wp1002-suppress-clouds.enabled",
        "wp1005-cloud-front-face-compensation.enabled",
        "wp1006-cloud-frozen-pixel-ab.enabled",
        "wp1007-cloud-cull-disabled-ab.enabled",
        "wp1008-cloud-depth-disabled-ab.enabled",
        "wp1010-cloud-depth-census.enabled",
        "wp1011-cloud-wpos-depth.enabled",
        "wp1012-cloud-wpos-depth-centered.enabled",
        "wp1013-cloud-depth-compare-atlas.enabled",
        "wp1014-cloud-fragment-depth-blend-atlas.enabled",
        "wp1015-cloud-late-depth-reassert.enabled",
        "wp1017-cloud-passive-contribution.enabled",
        "wp1019-cloud-fragment-inputs.enabled",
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
        "wp995-sky-bin-override.enabled",
        "wp996-sky-lifecycle.enabled",
        "wp997-render-bin-invocations.enabled",
        "wp998-sky-rejections.enabled",
    }
    if prohibited.intersection(sentinels):
        raise AssertionError("WP-1020 inherited an unrelated rendering diagnostic")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
