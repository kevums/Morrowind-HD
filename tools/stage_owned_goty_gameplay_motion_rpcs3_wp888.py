#!/usr/bin/env python3
"""Compose the WP-888 owner-only gameplay-motion diagnostic for RPCS3."""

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
    / "wp888-v1.67-gameplay-motion-trace-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp888-owned-goty-gameplay-motion-rpcs3"
)
DEFAULT_PROFILE = stage_wp860.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp860.DEFAULT_REFERENCE_AUDIT
EXPECTED_EBOOT_SHA256 = (
    "12dcfca7c52a54a7919ad498b1caead557f992386d95750b025c86703c2c44d5"
)
THIRD_PERSON_DELAY_SECONDS = 5.0
MOVEMENT_DELAY_SECONDS = 8.0
MOVEMENT_DURATION_SECONDS = 0.5
CONFIG_MARKER = "# WP-888 owner-only GOTY gameplay-motion RPCS3 diagnostic."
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
        work_package="WP-888",
        purpose="owner-only full-GOTY gameplay motion certification in RPCS3",
        source_work_package="WP-888 v1.67 opt-in gameplay presentation trace",
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        sound_enabled=True,
        sound_disable_scope=None,
        disable_idle_vanity=True,
        force_third_person_after_seconds=THIRD_PERSON_DELAY_SECONDS,
        force_player_movement_after_seconds=MOVEMENT_DELAY_SECONDS,
        force_player_movement_duration_seconds=MOVEMENT_DURATION_SECONDS,
        additional_sentinel_files={
            stage_wp860.GAMEPLAY_PRESENTATION_SENTINEL_PATH:
                stage_wp860.GAMEPLAY_PRESENTATION_SENTINEL_DATA,
        },
        result_metadata={
            "compact_quaternion_keys_enabled": True,
            "deep_memory_telemetry_opt_in_enabled": False,
            "third_person_transition_automated": True,
            "third_person_transition_delay_seconds": THIRD_PERSON_DELAY_SECONDS,
            "gameplay_motion_automated": True,
            "gameplay_motion_source": "self.controls",
            "gameplay_motion_uses_direct_position_write": False,
            "gameplay_motion_delay_seconds": MOVEMENT_DELAY_SECONDS,
            "gameplay_motion_duration_seconds": MOVEMENT_DURATION_SECONDS,
            "gameplay_presentation_trace_enabled": True,
            "gameplay_presentation_trace_interval_frames": 120,
            "openal_ps3_voice_budget_enabled": True,
            "openal_source_budget": 16,
            "openal_stream_buffer_count": 3,
            "openal_stream_buffer_milliseconds": 125,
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
