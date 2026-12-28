#!/usr/bin/env python3
"""Stage the owner-only WP968 opaque terrain-base RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_expansion_cell_rpcs3_wp958 as stage_wp958
import stage_owned_goty_graphics_quality_rpcs3_wp957 as stage_wp957
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp968-terrain-base-opaque-nativepack-v4/EBOOT.BIN"
)
EBOOT_SHA256 = "0e98c593de1475b41aa8a960d7d41515bb776547fdd431a3d01cc11d1f350b4a"
LINKED_ELF_SHA256 = (
    "bcc24c09656d102648dad25dfd8d46b641c4e5caf38630f37f604c5047012184"
)
CONFIG_MARKER = "# WP-968 opaque terrain-base RPCS3 diagnostic."
INITIAL_MASTER = "Morrowind.esm"
INITIAL_CELL = "Unknown Shipwreck, Cabin"
DOOR_SENTINEL = Path("USRDIR/openmw/wp961-door-activation.enabled")
GAMEPLAY_PRESENTATION_SENTINEL = Path(
    "USRDIR/openmw/wp888-gameplay-motion.enabled"
)
ENVIRONMENT_CENSUS_SENTINEL = Path(
    "USRDIR/openmw/wp967-environment-census.enabled"
)
SKY_ROUTE_SENTINEL = Path("USRDIR/openmw/wp967-route-sky.enabled")
TERRAIN_ROUTE_SENTINEL = Path("USRDIR/openmw/wp967-route-terrain.enabled")
TERRAIN_BASE_OPAQUE_SENTINEL = Path(
    "USRDIR/openmw/wp968-terrain-base-opaque.enabled"
)
ROUTE_MODES = ("combined",)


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
    if mode not in ROUTE_MODES:
        raise ValueError(f"Unsupported WP-968 route mode: {mode}")
    initial = stage_wp958.read_cell_metadata(
        data_root / INITIAL_MASTER, INITIAL_CELL
    )
    expected_initial = {
        "flags": 1,
        "record_bytes": 633,
        "reference_count": 7,
    }
    if initial != expected_initial:
        raise ValueError(f"WP-968 initial cabin drifted: {initial}")

    config_suffix = (
        stage_wp957.CONFIG_SUFFIX.replace(stage_wp957.CONFIG_MARKER, CONFIG_MARKER)
        .replace("OpenMW PS3 WP-957", "OpenMW PS3 WP-968 opaque terrain base")
    )
    if f"start={INITIAL_CELL}" not in config_suffix:
        raise AssertionError("WP-968 must begin in the ordinary shipwreck cabin")

    result = stage_wp938.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        work_package="WP-968",
        purpose="owner-only PS3 opaque terrain-base boundary diagnostic",
        source_work_package="WP-967 accepted native environment-route census",
        source_checkpoint="b95903b+WP968-terrain-base-opaque",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=config_suffix,
        config_marker=CONFIG_MARKER,
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "native sky and terrain routing with only the terrain base layer "
            "forced opaque/diffuse-only, per-category extraction/submission "
            "census, and a post-transition framebuffer"
        ),
        extra_result_metadata={
            "initial_master": INITIAL_MASTER,
            "initial_cell": INITIAL_CELL,
            "initial_cell_flags": initial["flags"],
            "initial_cell_record_bytes": initial["record_bytes"],
            "initial_cell_reference_count": initial["reference_count"],
            "input_device": "DualShock3",
            "input_route": "SDL controller A -> ControllerManager -> A_Activate",
            "input_device_id": 1,
            "input_button": "a",
            "openmw_action": "A_Activate",
            "openmw_action_id": 9,
            "focused_object_must_be_teleport_door": True,
            "destination_must_be_exterior": True,
            "ps3_exterior_active_grid_radius": 0,
            "departed_interior_resource_cache_trim": True,
            "desktop_exterior_active_grid_unchanged": True,
            "low_memory_exterior_preload_suppression": True,
            "low_memory_exterior_preload_reserve_bytes": 24 * 1024 * 1024,
            "low_memory_region_sound_suppression": True,
            "low_memory_region_sound_reserve_bytes": 24 * 1024 * 1024,
            "exploration_music_remains_enabled": True,
            "native_readback_retained_for_transition": True,
            "native_readback_retained_bytes": 1024 * 1024,
            "ps3_terrain_render_bin": "OpenMWPS3WorldBin",
            "ps3_terrain_base_bin": 0,
            "ps3_terrain_blend_bin": 1,
            "ps3_sky_render_bin": "OpenMWPS3WorldBin",
            "ps3_sky_bin": -1,
            "native_descendant_matching_callbacks_accepted": True,
            "desktop_render_bin_types_unchanged": True,
            "environment_census_mode": mode,
            "route_sky_natively": mode in ("sky-only", "combined"),
            "route_terrain_natively": mode in ("terrain-only", "combined"),
            "terrain_base_opaque_diagnostic": True,
            "terrain_base_blending_enabled": False,
            "terrain_base_blendmap_enabled": False,
            "terrain_blend_layers_unchanged": True,
            "accepted_baseline_evidence": (
                "reports/runtime/wp967-environment-census-rpcs3-0004"
            ),
            "direct_player_position_write": False,
            "direct_teleport": False,
            "engine_console_used": False,
            "post_transition_readback": (
                "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_frame.ppm"
            ),
            "gameplay_presentation_trace_enabled": True,
            "diagnostic_automation_compiled": True,
            "diagnostic_automation_release_default": False,
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "physical_ps3_evidence": False,
        },
        additional_sentinel_files={
            stage_wp957.DEFAULTS_SENTINEL: (
                b"WP-954 direct fopen-backed defaults.bin validation.\n"
            ),
            stage_wp957.QUALITY_SENTINEL: (
                b"WP-957 balanced graphics-quality runtime validation.\n"
            ),
            GAMEPLAY_PRESENTATION_SENTINEL: (
                b"WP-961 post-door gameplay presentation validation.\n"
            ),
            DOOR_SENTINEL: b"WP-961 controller-driven door activation diagnostic.\n",
            ENVIRONMENT_CENSUS_SENTINEL: (
                b"WP-968 retains the WP-967 environment-route census.\n"
            ),
            **(
                {SKY_ROUTE_SENTINEL: b"WP-968 route sky natively.\n"}
                if mode in ("sky-only", "combined") else {}
            ),
            **(
                {TERRAIN_ROUTE_SENTINEL: b"WP-968 route terrain natively.\n"}
                if mode in ("terrain-only", "combined") else {}
            ),
            TERRAIN_BASE_OPAQUE_SENTINEL: (
                b"WP-968 force only the terrain base layer opaque/diffuse-only.\n"
            ),
        },
    )
    if not result["owner_content_linked_not_copied"]:
        raise AssertionError("WP-968 owner content was not linked")
    if not result["payload_manifest_excludes_game_content"]:
        raise AssertionError("WP-968 payload manifest contains game content")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--mode", choices=ROUTE_MODES, required=True)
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
        args.output_root or (
            ROOT / "artifacts/diagnostics"
            / "wp968-owned-goty-terrain-base-opaque-rpcs3-v4"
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
