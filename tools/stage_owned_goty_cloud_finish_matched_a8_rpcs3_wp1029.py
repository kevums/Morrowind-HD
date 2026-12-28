#!/usr/bin/env python3
"""Stage WP1029 equal-instrumentation ordinary A8 finish A/B modes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_cloud_contract_rpcs3_wp1003 as stage_wp1003
import stage_owned_goty_cloud_raster_candidates_rpcs3_wp1004 as stage_wp1004
import stage_owned_goty_main_display_a8_rpcs3_wp1025 as stage_wp1025
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp1029-cloud-finish-matched-nativepack-v1/EBOOT.BIN"
EBOOT_SHA256 = "2ef69a430469a22a13d4c3aec291cfc746368524f0da39719589555ffb0fc766"
LINKED_ELF_SHA256 = "6cb1c45a884fa0c94dc360ac39d590f965484d30b7389226f0eaa1d60ef5f316"
DEFAULT_OUTPUT_ROOTS = {
    "control": ROOT / "artifacts/diagnostics/wp1029-owned-goty-cloud-finish-matched-control-a8-rpcs3-v1",
    "variant": ROOT / "artifacts/diagnostics/wp1029-owned-goty-cloud-finish-matched-variant-a8-rpcs3-v1",
}
CONTROL_SENTINEL = Path("USRDIR/openmw/wp1029-cloud-finish-matched-control.enabled")
VARIANT_SENTINEL = Path("USRDIR/openmw/wp1029-cloud-finish-matched-variant.enabled")


def build_stage(
    mode: str,
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    if mode not in DEFAULT_OUTPUT_ROOTS:
        raise ValueError(f"unsupported WP1029 mode: {mode}")
    finish = mode == "variant"
    selected_sentinel = VARIANT_SENTINEL if finish else CONTROL_SENTINEL
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1029",
        config_marker=f"# WP-1029 equal-instrumentation A8 finish {mode}.",
        config_title=f"OpenMW PS3 WP-1029 equal-instrumentation A8 finish {mode}",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1028 same-EBOOT finish-disabled A8 control",
        source_checkpoint=f"5d80bb8+WP1029-cloud-finish-matched-{mode}",
        accepted_baseline_evidence="reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001",
        result_purpose=(
            "run equal stdout and marker instrumentation with "
            f"the pre-cloud RSX finish {'enabled' if finish else 'disabled'}"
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
            "main_display_surface_mode": "a8",
            "main_display_surface_format": "a8r8g8b8",
            "main_display_a8_candidate_enabled": True,
            "main_display_only": True,
            "cloud_finish_matched_mode": mode,
            "cloud_finish_matched_numeric_mode": 1 if finish else 0,
            "cloud_finish_matched_finish": finish,
            "cloud_finish_matched_finish_count": 1 if finish else 0,
            "cloud_finish_matched_stdout_record": True,
            "cloud_finish_matched_marker_write": True,
            "cloud_finish_matched_instrumentation": "matched",
            "cloud_finish_matched_only_rsx_difference": "rsxFinish",
            "ordinary_production_draw": True,
            "diagnostic_transfer": False,
            "diagnostic_readback": False,
            "diagnostic_clear": False,
            "diagnostic_duplicate_draw": False,
            "diagnostic_render_state_changed": False,
            "diagnostic_draw_or_shader_sentinel_present": False,
            "production_behavior_changed": False,
            "diagnostic_behavior": "equal_instrumentation_finish_ab",
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: b"WP-1029 retains accepted terrain blend layer ordinal two.\n",
            stage_wp1000.THIRD_LAYER_SENTINEL: b"WP-1029 retains accepted terrain blend layer ordinal three.\n",
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: b"WP-1029 retains the accepted sky and terrain route census.\n",
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: b"WP-1029 retains exact live sky leaf tracing.\n",
            stage_wp1000.SKY_NATIVE_SENTINEL: b"WP-1029 retains successful native sky submission tracing.\n",
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: b"WP-1029 retains the accepted cloud input and clip trace.\n",
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: b"WP-1029 retains cloud raster-candidate tracing.\n",
            stage_wp1025.MAIN_DISPLAY_A8_SENTINEL: b"WP-1029 selects A8R8G8B8 for ordinary main-display surfaces only.\n",
            selected_sentinel: (
                b"WP-1029 equal instrumentation with one pre-cloud finish.\n"
                if finish
                else b"WP-1029 equal instrumentation without a pre-cloud finish.\n"
            ),
        },
        route_sky_enabled=True,
    )
    if result["work_package"] != "WP-1029":
        raise AssertionError("WP-1029 stage identity drifted")
    sentinels = set(result["enabled_sentinels"])
    if selected_sentinel.name not in sentinels:
        raise AssertionError("WP-1029 selected finish sentinel is missing")
    opposite = CONTROL_SENTINEL if finish else VARIANT_SENTINEL
    prohibited = {
        opposite.name,
        "wp1027-cloud-finish-only-a8.enabled",
        "wp1026-cloud-passive-a8.enabled",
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
        "wp1020-cloud-final-output.enabled",
        "wp1021-cloud-late-blend-reassert.enabled",
        "wp1022-cloud-production-alpha.enabled",
        "wp1023-cloud-a8-blend.enabled",
        "wp1024-cloud-a8-rebind.enabled",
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
        raise AssertionError("WP-1029 inherited an unrelated diagnostic")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=sorted(DEFAULT_OUTPUT_ROOTS), required=True)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.mode,
        args.source_stage,
        args.eboot,
        args.output_root or DEFAULT_OUTPUT_ROOTS[args.mode],
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
