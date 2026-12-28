#!/usr/bin/env python3
"""Stage the owner-only WP965 sustained multi-cell roaming diagnostic."""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_expansion_cell_rpcs3_wp958 as stage_wp958
import stage_owned_goty_graphics_quality_rpcs3_wp957 as stage_wp957
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp965-multi-cell-roaming-nativepack-v7/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp965-owned-goty-multi-cell-roaming-rpcs3-v7"
)
EBOOT_SHA256 = "afb013253a3c5f059f4d62f82aeb4b7b47c654701d6a34dfde6a574b02231062"
LINKED_ELF_SHA256 = (
    "87417ad0f5edd1085610ac1ed46cd4e3a5a7698dd315add78355337b056c82c9"
)
CONFIG_MARKER = "# WP-965 sustained multi-cell exterior roaming RPCS3 diagnostic."
INITIAL_MASTER = "Morrowind.esm"
INITIAL_CELL = "Unknown Shipwreck, Cabin"
DOOR_SENTINEL = Path("USRDIR/openmw/wp961-door-activation.enabled")
MULTI_CELL_ROAMING_SENTINEL = Path("USRDIR/openmw/wp965-multi-cell-roaming.enabled")
GAMEPLAY_PRESENTATION_SENTINEL = Path(
    "USRDIR/openmw/wp888-gameplay-motion.enabled"
)


def read_exterior_cell_metadata(
    master_path: Path, targets: set[tuple[int, int]]
) -> dict[tuple[int, int], dict[str, int]]:
    """Read owned TES3 exterior CELL sizes and reference counts by grid."""
    data = master_path.resolve(strict=True).read_bytes()
    offset = 0
    matches: dict[tuple[int, int], dict[str, int]] = {}
    while offset + stage_wp958.RECORD_HEADER.size <= len(data):
        record_name, record_size, _unused, _record_flags = (
            stage_wp958.RECORD_HEADER.unpack_from(data, offset)
        )
        record_start = offset + stage_wp958.RECORD_HEADER.size
        record_end = record_start + record_size
        if record_end > len(data):
            raise ValueError(f"truncated record in {master_path.name} at {offset}")
        if record_name == b"CELL":
            subrecord_offset = record_start
            cell_flags: int | None = None
            grid: tuple[int, int] | None = None
            reference_count = 0
            while subrecord_offset + stage_wp958.SUBRECORD_HEADER.size <= record_end:
                subrecord_name, subrecord_size = (
                    stage_wp958.SUBRECORD_HEADER.unpack_from(data, subrecord_offset)
                )
                payload_start = subrecord_offset + stage_wp958.SUBRECORD_HEADER.size
                payload_end = payload_start + subrecord_size
                if payload_end > record_end:
                    raise ValueError(
                        f"truncated CELL subrecord in {master_path.name}"
                    )
                if subrecord_name == b"FRMR":
                    reference_count += 1
                elif (
                    subrecord_name == b"DATA"
                    and subrecord_size >= 12
                    and cell_flags is None
                ):
                    cell_flags, grid_x, grid_y = struct.unpack_from(
                        "<Iii", data, payload_start
                    )
                    grid = (grid_x, grid_y)
                subrecord_offset = payload_end
            if grid in targets and cell_flags is not None and cell_flags & 0x01 == 0:
                if grid in matches:
                    raise ValueError(f"duplicate exterior CELL {grid} in {master_path.name}")
                matches[grid] = {
                    "flags": cell_flags,
                    "record_bytes": record_size,
                    "reference_count": reference_count,
                }
        offset = record_end
    missing = targets - matches.keys()
    if missing:
        raise ValueError(
            f"missing exterior CELL grids in {master_path.name}: {sorted(missing)}"
        )
    return matches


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
        raise ValueError(f"WP-965 initial cabin drifted: {initial}")

    adjacent_grids = {(15, 4), (17, 4), (16, 3), (16, 5)}
    adjacent = read_exterior_cell_metadata(
        data_root / INITIAL_MASTER, adjacent_grids
    )
    adjacent_reference_counts = {
        f"{grid_x},{grid_y}": adjacent[(grid_x, grid_y)]["reference_count"]
        for grid_x, grid_y in sorted(adjacent)
    }
    expected_adjacent_reference_counts = {
        "15,4": 123,
        "16,3": 133,
        "16,5": 162,
        "17,4": 246,
    }
    if adjacent_reference_counts != expected_adjacent_reference_counts:
        raise ValueError(
            "WP-965 adjacent exterior audit drifted: "
            f"{adjacent_reference_counts}"
        )
    streaming_destination = (16, 5)
    if streaming_destination not in adjacent:
        raise AssertionError("WP-965 streaming destination is not adjacent")

    config_suffix = (
        stage_wp957.CONFIG_SUFFIX.replace(stage_wp957.CONFIG_MARKER, CONFIG_MARKER)
        .replace("OpenMW PS3 WP-957", "OpenMW PS3 WP-965 multi-cell roaming")
    )
    if f"start={INITIAL_CELL}" not in config_suffix:
        raise AssertionError("WP-965 must begin in the ordinary shipwreck cabin")

    result = stage_wp938.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        work_package="WP-965",
        purpose="owner-only sustained controller-driven multi-cell exterior roaming RPCS3 diagnostic",
        source_work_package="WP-961 door transition plus accepted WP-962/WP-964 evidence",
        source_checkpoint="fea0604+WP965-multi-cell-roaming",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=config_suffix,
        config_marker=CONFIG_MARKER,
        result_purpose=(
            "ordinary controller route through exterior cells (16,4), (15,4), "
            "and revisited (16,4), repeated dynamic reference lifecycle, and "
            "two distinct later framebuffer gates"
        ),
        extra_result_metadata={
            "initial_master": INITIAL_MASTER,
            "initial_cell": INITIAL_CELL,
            "initial_cell_flags": initial["flags"],
            "initial_cell_record_bytes": initial["record_bytes"],
            "initial_cell_reference_count": initial["reference_count"],
            "input_device": "DualShock3",
            "input_button": "a",
            "input_route": (
                "SDL controller A -> cabin door -> SDL left-stick axes -> "
                "OpenMW left-stick X west into adjacent cell (15,4) -> exact "
                "left-stick X reverse to cell (16,4)"
            ),
            "input_device_id": 1,
            "door_openmw_action": "A_Activate",
            "door_openmw_action_id": 9,
            "openmw_action": "A_Activate",
            "openmw_action_id": 9,
            "focused_object_must_be_teleport_door": True,
            "destination_must_be_exterior": True,
            "movement_openmw_actions": [
                "A_MoveForwardBackward",
                "A_MoveLeftRight",
            ],
            "movement_openmw_action_ids": [46, 47],
            "controller_vector_probe_seconds": 0.5,
            "controller_vector_probe_settle_seconds": 0.25,
            "controller_direction_selected_from_observed_motion": True,
            "source_exterior_grid_x": 16,
            "source_exterior_grid_y": 4,
            "destination_exterior_grid_x": streaming_destination[0],
            "destination_exterior_grid_y": streaming_destination[1],
            "destination_master_reference_count": adjacent[streaming_destination][
                "reference_count"
            ],
            "multi_cell_roaming_destination_master_reference_count": adjacent[(15, 4)][
                "reference_count"
            ],
            "adjacent_master_reference_counts": adjacent_reference_counts,
            "controller_route_policy": (
                "independent west/east left-stick X round trip after the door "
                "transition readback"
            ),
            "destination_must_be_adjacent_exterior": True,
            "ps3_exterior_active_grid_radius": 0,
            "ps3_exterior_loading_threshold": 0,
            "desktop_exterior_loading_threshold_unchanged": True,
            "departed_interior_resource_cache_trim": True,
            "departed_exterior_resource_cache_trim": True,
            "departed_scene_unref_flush_wait": True,
            "departed_scene_unref_flush_scope": "explicit_ps3_loading_boundary",
            "departed_scene_unref_destruction_thread": "normal_work_queue",
            "departed_terrain_view_cache_clear": True,
            "departed_terrain_view_cache_clear_scope": "explicit_ps3_loading_boundary",
            "departed_native_world_resource_cache_clear": True,
            "native_world_readback_suspended_during_resource_clear": True,
            "native_world_readback_reacquired_after_streaming": True,
            "desktop_unref_queue_unchanged": True,
            "desktop_terrain_view_cache_unchanged": True,
            "desktop_exterior_active_grid_unchanged": True,
            "low_memory_exterior_preload_suppression": True,
            "low_memory_exterior_preload_reserve_bytes": 24 * 1024 * 1024,
            "low_memory_region_sound_suppression": True,
            "low_memory_region_sound_reserve_bytes": 24 * 1024 * 1024,
            "exploration_music_suspended_at_loading_boundary": True,
            "exploration_music_resumed_after_loading": True,
            "exploration_music_remains_enabled": True,
            "native_readback_retained_for_transition": True,
            "native_readback_retained_bytes": 1024 * 1024,
            "allocator_arena_instrumented_at_loading_boundary": True,
            "allocator_trim_enabled_at_loading_boundary": True,
            "allocator_trim_pad_bytes": 0,
            "heap_physical_page_bytes": 64 * 1024,
            "heap_growth_region_bytes": 128 * 1024,
            "heap_max_region_objects": 2048,
            "heap_mapper_object_limit_avoided": True,
            "per_reference_cell_memory_telemetry": False,
            "diagnostic_bounded_exterior_reference_insert": False,
            "exterior_reference_activation_radius": 2048,
            "exterior_reference_retirement_radius": 2560,
            "exterior_reference_minimum_initial_references": 8,
            "exterior_reference_update_distance": 256,
            "exterior_reference_update_seconds": 0.25,
            "exterior_reference_activation_memory_floor_bytes": 2 * 1024 * 1024,
            "exterior_reference_activations_per_update": 1,
            "dynamic_exterior_reference_residency": True,
            "dynamic_residency_target_distance": 3500,
            "dynamic_residency_controller_axes": {
                "left_y": -32768,
                "left_x": 32767,
            },
            "return_traversal_source_grid_x": 16,
            "return_traversal_source_grid_y": 5,
            "return_traversal_destination_grid_x": 16,
            "return_traversal_destination_grid_y": 4,
            "return_traversal_controller_axes": {
                "left_y": 32767,
                "left_x": -32768,
            },
            "return_traversal_requires_prior_dynamic_residency": True,
            "return_traversal_requires_revisited_cell_reload": True,
            "multi_cell_roaming_outbound_source_grid_x": 16,
            "multi_cell_roaming_outbound_source_grid_y": 4,
            "multi_cell_roaming_outbound_destination_grid_x": 15,
            "multi_cell_roaming_outbound_destination_grid_y": 4,
            "multi_cell_roaming_return_destination_grid_x": 16,
            "multi_cell_roaming_return_destination_grid_y": 4,
            "multi_cell_roaming_target_distance": 3500,
            "multi_cell_roaming_boundary_clearance": 512,
            "multi_cell_roaming_return_minimum_distance": 2000,
            "multi_cell_roaming_minimum_frame_world_draws": 4,
            "multi_cell_roaming_post_session_observation_seconds": 300,
            "ps3_transparent_depth_legacy_blit_bypassed": True,
            "multi_cell_roaming_outbound_controller_axes": {
                "left_y": 0,
                "left_x": -32768,
            },
            "multi_cell_roaming_return_controller_axes": {
                "left_y": 0,
                "left_x": 32767,
            },
            "multi_cell_roaming_requires_wp961_door_readback": True,
            "multi_cell_roaming_requires_wp964_readback": False,
            "multi_cell_roaming_requires_two_varied_readbacks": True,
            "accepted_prerequisite_evidence": [
                "reports/runtime/wp963-owned-dynamic-residency-rpcs3-0001",
                "reports/runtime/wp964-owned-return-traversal-rpcs3-0004",
            ],
            "native_readback_initial_reservation_bytes": 1024 * 1024,
            "native_readback_boundary_release_bytes": 1024 * 1024,
            "direct_player_position_write": False,
            "direct_teleport": False,
            "engine_console_used": False,
            "post_stream_readback": (
                "/dev_hdd0/tmp/openmw_ps3_wp965_roaming_return_frame.ppm"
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
                b"WP-965 multi-cell roaming gameplay presentation validation.\n"
            ),
            DOOR_SENTINEL: b"WP-961 controller-driven door activation diagnostic.\n",
            MULTI_CELL_ROAMING_SENTINEL: (
                b"WP-965 sustained controller-driven multi-cell roaming diagnostic.\n"
            ),
        },
    )
    if not result["owner_content_linked_not_copied"]:
        raise AssertionError("WP-965 owner content was not linked")
    if not result["payload_manifest_excludes_game_content"]:
        raise AssertionError("WP-965 payload manifest contains game content")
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
