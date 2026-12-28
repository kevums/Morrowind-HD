#!/usr/bin/env python3
"""Stage the owner-only WP966 native environment-bin routing diagnostic."""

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
    / "artifacts/diagnostics/wp966-environment-bin-routing-nativepack-v1/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp966-owned-goty-environment-bin-routing-rpcs3-v1"
)
EBOOT_SHA256 = "f0330c816679a1904048bedbedf07ccd82ec26ecaacbe781a938c83cee8ce497"
LINKED_ELF_SHA256 = (
    "7a75c0842e6b9f30ee051b9899f9d9344785bd6f784cdb339050f91b5bf25ab4"
)
CONFIG_MARKER = "# WP-966 native environment-bin routing RPCS3 diagnostic."
INITIAL_MASTER = "Morrowind.esm"
INITIAL_CELL = "Unknown Shipwreck, Cabin"
DOOR_SENTINEL = Path("USRDIR/openmw/wp961-door-activation.enabled")
GAMEPLAY_PRESENTATION_SENTINEL = Path(
    "USRDIR/openmw/wp888-gameplay-motion.enabled"
)
ENVIRONMENT_BIN_SENTINEL = Path(
    "USRDIR/openmw/wp966-environment-bin-routing.enabled"
)


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    initial = stage_wp958.read_cell_metadata(
        data_root / INITIAL_MASTER, INITIAL_CELL
    )
    expected_initial = {
        "flags": 1,
        "record_bytes": 633,
        "reference_count": 7,
    }
    if initial != expected_initial:
        raise ValueError(f"WP-966 initial cabin drifted: {initial}")

    config_suffix = (
        stage_wp957.CONFIG_SUFFIX.replace(stage_wp957.CONFIG_MARKER, CONFIG_MARKER)
        .replace("OpenMW PS3 WP-957", "OpenMW PS3 WP-966 environment bins")
    )
    if f"start={INITIAL_CELL}" not in config_suffix:
        raise AssertionError("WP-966 must begin in the ordinary shipwreck cabin")

    result = stage_wp938.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        work_package="WP-966",
        purpose="owner-only PS3 terrain/sky native render-bin routing RPCS3 diagnostic",
        source_work_package="WP-965 accepted multi-cell controller roaming",
        source_checkpoint="1351eac+WP966-environment-bin-routing",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=config_suffix,
        config_marker=CONFIG_MARKER,
        result_purpose=(
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), direct "
            "terrain/sky native-bin execution markers, and a materially improved "
            "post-transition framebuffer"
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
            "accepted_baseline_evidence": (
                "reports/runtime/wp965-owned-multi-cell-roaming-rpcs3-0011"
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
            ENVIRONMENT_BIN_SENTINEL: (
                b"WP-966 native terrain and sky render-bin routing diagnostic.\n"
            ),
        },
    )
    if not result["owner_content_linked_not_copied"]:
        raise AssertionError("WP-966 owner content was not linked")
    if not result["payload_manifest_excludes_game_content"]:
        raise AssertionError("WP-966 payload manifest contains game content")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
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
