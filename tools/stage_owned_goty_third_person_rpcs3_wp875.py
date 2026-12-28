#!/usr/bin/env python3
"""Compose the WP-875 owner-only third-person transition diagnostic for RPCS3."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860
import stage_owned_goty_sound_rpcs3_wp865 as stage_wp870


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp887-v1.66-lean-compact-quaternion-keys-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp875-owned-goty-third-person-rpcs3"
)
DEFAULT_PROFILE = stage_wp860.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp860.DEFAULT_REFERENCE_AUDIT
EXPECTED_EBOOT_SHA256 = (
    "5ed9435b61adafc1e67785b9e49b1e3cced1ed2a4f872ca16f03c2dbca251686"
)
THIRD_PERSON_DELAY_SECONDS = 5.0
MUSIC_SUSPEND_BEFORE_SECONDS = 0.0
MUSIC_SUSPEND_AFTER_SECONDS = 0.0
CONFIG_MARKER = "# WP-875 owner-only GOTY third-person transition RPCS3 diagnostic."
CONFIG_SUFFIX = stage_wp870.CONFIG_SUFFIX.replace(stage_wp870.CONFIG_MARKER, CONFIG_MARKER)


def build_stage(
    source_stage: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    return stage_wp860.build_stage(
        source_stage,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        settings_profile=stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
        work_package="WP-875",
        purpose="owner-only full-GOTY third-person transition certification in RPCS3",
        source_work_package="WP-887 lean compact quaternion-key runtime",
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        sound_enabled=True,
        sound_disable_scope=None,
        disable_idle_vanity=True,
        force_third_person_after_seconds=THIRD_PERSON_DELAY_SECONDS,
        third_person_music_suspend_before_seconds=MUSIC_SUSPEND_BEFORE_SECONDS,
        third_person_music_suspend_after_seconds=MUSIC_SUSPEND_AFTER_SECONDS,
        result_metadata={
            "openal_ps3_voice_budget_enabled": True,
            "openal_source_budget": 16,
            "openal_initial_voice_budget": 8,
            "openal_voice_growth_block": 8,
            "openal_async_event_capacity": 31,
            "openal_efx_enabled": False,
            "camera_tracking_path_preallocated_nodes": 16,
            "single_base_skeleton_cache_enabled": True,
            "early_obsolete_view_root_release_enabled": True,
            "replacement_view_state_set_preserved": True,
            "view_change_resource_cache_eviction_enabled": True,
            "camera_transition_memory_telemetry_enabled": True,
            "npc_rebuild_substage_memory_telemetry_enabled": False,
            "post_assembly_cache_eviction_enabled": True,
            "animation_source_substage_memory_telemetry_enabled": False,
            "preassembly_keyframe_preload_enabled": True,
            "keyframe_manager_substage_memory_telemetry_enabled": False,
            "nif_record_substage_memory_telemetry_enabled": False,
            "key_map_substage_memory_telemetry_enabled": False,
            "deep_memory_telemetry_opt_in_enabled": False,
            "compact_quaternion_keys_enabled": True,
            "ps3_audio_stream_format_followup_enabled": True,
            "unattended_vanity_transition_enabled": False,
            "third_person_transition_automated": True,
            "third_person_transition_delay_seconds": THIRD_PERSON_DELAY_SECONDS,
            "third_person_transition_path": "camera.setMode(MODE.ThirdPerson)",
            "third_person_music_suspend_before_seconds": MUSIC_SUSPEND_BEFORE_SECONDS,
            "third_person_music_suspend_after_seconds": MUSIC_SUSPEND_AFTER_SECONDS,
            "third_person_music_suspension_enabled": False,
            "manual_camera_mode_switch_enabled": True,
            "openal_stream_buffer_count": 3,
            "openal_stream_buffer_milliseconds": 125,
            "openal_stream_queue_milliseconds": 375,
            "sound_buffer_cache_min_mib": 1,
            "sound_buffer_cache_max_mib": 1,
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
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
