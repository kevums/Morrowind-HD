#!/usr/bin/env python3
"""Stage the owner-only WP973 unmatched-orthographic WorldLit A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp973-unmatched-orthographic-guard-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "8ce055958fbc4c65eccf6c99c45042443ae552d42540ae5a2e93bd6b17b3dec3"
LINKED_ELF_SHA256 = (
    "1810e7df0d58c504b504fbf88d719eefa0267fc47dd0ee53635e05716ee6e247"
)
CONFIG_MARKER = "# WP-973 unmatched orthographic WorldLit guard RPCS3 A/B."
GEOMETRY_BOUNDARY_SENTINEL = Path(
    "USRDIR/openmw/wp971-ordinary-geometry-boundary.enabled"
)
CAMERA_PASS_SURFACE_SENTINEL = Path(
    "USRDIR/openmw/wp972-camera-pass-surface.enabled"
)
ORTHOGRAPHIC_GUARD_SENTINEL = Path(
    "USRDIR/openmw/wp973-unmatched-orthographic-worldlit-guard.enabled"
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
        work_package="WP-973",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-973 orthographic guard",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package=(
            "WP-972 accepted orthographic WorldLit main-display identity"
        ),
        source_checkpoint="bbd974c+WP973-unmatched-orthographic-worldlit-guard",
        accepted_baseline_evidence=(
            "reports/runtime/wp972-camera-pass-surface-rpcs3-0003"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "ordinary_geometry_boundary_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp971_ordinary_geometry_boundary.txt"
            ),
            "camera_pass_bridge_trace": "OPENMW_PS3_WP972_BRIDGE_DRAW",
            "rsx_surface_trace": "OPENMW_PS3_WP972_RSX_WORLD_DRAW",
            "orthographic_guard_trace": (
                "OPENMW_PS3_WP973_ORTHOGRAPHIC_GUARD"
            ),
            "orthographic_guard_unique_decision_limit": 128,
            "orthographic_guard_projection": "orthographic",
            "orthographic_guard_original_program": "world_lit",
            "orthographic_guard_requires_unmatched_cascade": True,
            "orthographic_guard_requires_zero_shadow_bindings": True,
            "perspective_worldlit_retained": True,
            "release_default": False,
        },
        additional_sentinel_files={
            GEOMETRY_BOUNDARY_SENTINEL: (
                b"WP-973 retains the bounded WP-971 ordinary geometry trace.\n"
            ),
            CAMERA_PASS_SURFACE_SENTINEL: (
                b"WP-973 retains WP-972 camera/pass/RSX surface tracing.\n"
            ),
            ORTHOGRAPHIC_GUARD_SENTINEL: (
                b"WP-973 suppresses only unmatched zero-shadow-binding "
                b"orthographic WorldLit draws for an RPCS3-only causal A/B.\n"
            ),
        },
    )
    if result["work_package"] != "WP-973":
        raise AssertionError("WP-973 stage identity drifted")
    if not result["terrain_blend_selected_submission_enabled"]:
        raise AssertionError("WP-973 must preserve WP-970 terrain submission")
    expected = {
        "wp971-ordinary-geometry-boundary.enabled",
        "wp972-camera-pass-surface.enabled",
        "wp973-unmatched-orthographic-worldlit-guard.enabled",
    }
    if not expected.issubset(result["enabled_sentinels"]):
        raise AssertionError("WP-973 diagnostic sentinels are missing")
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
            / "wp973-owned-goty-unmatched-orthographic-guard-rpcs3-v1"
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
