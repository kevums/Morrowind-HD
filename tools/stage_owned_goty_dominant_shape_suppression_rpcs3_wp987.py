#!/usr/bin/env python3
"""Stage the owner-only WP987 dominant-shape suppression A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_post_door_all_negative_w_guard_rpcs3_wp983 as stage_wp983


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp987-dominant-shape-ab-nativepack-v3/"
    "EBOOT.BIN"
)
EBOOT_SHA256 = "e1bc25eaa1e731c871ce16acf4d15ac680f9f2cb40ae92ca992013443939ea23"
LINKED_ELF_SHA256 = (
    "c29722b2d04e3481f8b2cabb0ebdb3009571cd34ca0c48a28c26c2a9c4dfb611"
)
CONFIG_MARKER = "# WP-987 exact dominant-shape suppression A/B."
SUPPRESSION_SENTINEL = Path(
    "USRDIR/openmw/wp987-dominant-shape-suppression.enabled"
)
CONTROL_SENTINEL = Path("USRDIR/openmw/wp987-dominant-shape-control.enabled")
TARGET_VERTICES = 3004
TARGET_TRIANGLES = 2509


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    mode: str,
    variant: str,
    force: bool,
) -> dict[str, object]:
    suppress = variant == "suppressed"
    sentinel = SUPPRESSION_SENTINEL if suppress else CONTROL_SENTINEL
    result = stage_wp983.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        mode,
        "control",
        force,
        work_package="WP-987",
        config_marker=f"{CONFIG_MARKER} Variant: {variant}.",
        config_title=f"OpenMW PS3 WP-987 dominant-shape {variant} A/B",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-986 v3 accepted identity overlay",
        source_checkpoint="a7b65ce+WP987-dominant-shape-suppression",
        result_purpose=(
            "suppress only the ordinary perspective WorldLit source with "
            "3004 vertices and 2509 triangles after the two-cycle POV route, "
            "retain every other source, and capture one completed exterior "
            "frame for comparison with the accepted WP986 baseline"
        ),
        extra_result_metadata={
            "dominant_shape_suppression_enabled": True,
            "dominant_shape_suppression_variant": variant,
            "dominant_shape_control_enabled": not suppress,
            "dominant_shape_suppression_release_default": False,
            "dominant_shape_suppression_target_vertices": TARGET_VERTICES,
            "dominant_shape_suppression_target_triangles": TARGET_TRIANGLES,
            "dominant_shape_suppression_target_expected_occurrences": 1,
            "dominant_shape_suppression_program": "world_lit",
            "dominant_shape_suppression_environment_route": "none",
            "dominant_shape_suppression_projection": "perspective",
            "dominant_shape_suppression_after_camera_toggle": True,
            "dominant_shape_suppression_before_backend_submit": True,
            "dominant_shape_suppression_non_targets_retained": True,
            "dominant_shape_suppression_fail_closed": True,
            "post_door_readback_waits_for_dominant_shape_suppression": True,
            "dominant_shape_suppression_trace": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp987_dominant_shape_suppression.txt"
            ),
            "dominant_shape_suppression_ready_marker": (
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp987_dominant_shape_suppression_ready.txt"
            ),
            "identity_overlay_enabled": False,
            "contribution_atlas_enabled": False,
            "matrix_convention_anchor_enabled": False,
            "production_rendering_behavior_changed": False,
            "rendering_behavior_changed": suppress,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            sentinel: (
                f"WP-987 {variant} variant targets only the ordinary perspective "
                "WorldLit shape (3004 vertices, 2509 triangles) after the "
                "completed POV route. The control submits it; the suppressed "
                "variant omits it. All non-target sources remain submitted. "
                "Release default is off. RPCS3 diagnostic only.\n"
            ).encode("ascii")
        },
    )
    required = {
        stage_wp983.SECOND_LAYER_SENTINEL.name,
        stage_wp983.THIRD_LAYER_SENTINEL.name,
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_CONTROL_SENTINEL.name,
        sentinel.name,
    }
    if not required.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-987 required sentinels are missing")
    prohibited = {
        stage_wp983.POST_DOOR_ALL_NEGATIVE_W_GUARD_SENTINEL.name,
        "wp984-matrix-convention-anchor.enabled",
        "wp985-contribution-atlas.enabled",
        "wp986-identity-overlay.enabled",
        (CONTROL_SENTINEL if suppress else SUPPRESSION_SENTINEL).name,
    }
    if prohibited.intersection(result["enabled_sentinels"]):
        raise AssertionError("WP-987 must isolate exact-shape suppression")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path,
        default=stage_wp983.stage_wp895.DEFAULT_SOURCE_STAGE,
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument(
        "--mode", choices=stage_wp983.stage_wp969.ROUTE_MODES, default="combined"
    )
    parser.add_argument(
        "--variant", choices=("control", "suppressed"), default="suppressed"
    )
    parser.add_argument(
        "--output-root", type=Path,
        default=ROOT / (
            "artifacts/diagnostics/"
            "wp987-owned-goty-dominant-shape-suppressed-rpcs3-v3"
        ),
    )
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument(
        "--profile", type=Path, default=stage_wp983.stage_wp895.DEFAULT_PROFILE
    )
    parser.add_argument(
        "--reference-audit", type=Path,
        default=stage_wp983.stage_wp895.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.mode,
        args.variant,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
