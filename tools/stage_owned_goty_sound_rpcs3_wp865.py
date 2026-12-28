#!/usr/bin/env python3
"""Compose the exact WP-870 engine with owner GOTY data and bounded PS3 audio."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp870-v1.54-deferred-music-stream-floor-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp865-owned-goty-sound-rpcs3"
)
DEFAULT_PROFILE = stage_wp860.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp860.DEFAULT_REFERENCE_AUDIT
EXPECTED_EBOOT_SHA256 = (
    "33144f944bafac960c6b9c2b8ab5293085725960b60d579931ac960ec2e0f0d5"
)
CONFIG_MARKER = "# WP-870 owner-only GOTY bounded-sound RPCS3 diagnostic."
CONFIG_SUFFIX = (
    stage_wp860.CONFIG_SUFFIX
    .replace(stage_wp860.CONFIG_MARKER, CONFIG_MARKER)
    .replace("no-sound=true\n", "no-sound=false\n")
    .replace("OpenMW PS3 WP860", "OpenMW PS3 WP870")
)
PS3_SOUND_FLOOR_SETTINGS = (
    stage_wp860.PS3_BOOT_FLOOR_SETTINGS
    .replace("[Sound]\n", "[Sound]\ndevice = PS3 System Audio\n")
    .replace("buffer cache max = 4", "buffer cache max = 1")
)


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
        settings_profile=PS3_SOUND_FLOOR_SETTINGS,
        work_package="WP-870",
        purpose="owner-only full-GOTY bounded PS3 audio certification in RPCS3",
        source_work_package="WP-870 deferred-music stream-floor free runtime",
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        sound_enabled=True,
        sound_disable_scope=None,
        disable_idle_vanity=True,
        result_metadata={
            "openal_ps3_voice_budget_enabled": True,
            "openal_source_budget": 16,
            "openal_initial_voice_budget": 8,
            "openal_voice_growth_block": 8,
            "openal_async_event_capacity": 31,
            "openal_efx_enabled": False,
            "openal_efx_disable_scope": "PS3 bounded-audio memory profile only",
            "camera_tracking_path_preallocated_nodes": 16,
            "music_start_deferred_sound_updates": 1,
            "openal_stream_buffer_count": 3,
            "openal_stream_buffer_milliseconds": 125,
            "openal_stream_queue_milliseconds": 375,
            "unattended_vanity_transition_enabled": False,
            "manual_camera_mode_switch_enabled": True,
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
