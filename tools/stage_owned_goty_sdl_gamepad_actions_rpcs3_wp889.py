#!/usr/bin/env python3
"""Compose the WP-889 owner-only SDL gamepad action diagnostic for RPCS3."""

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
    / "wp889-v1.69-sdl-gamepad-inventory-blend-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT
    / "artifacts"
    / "diagnostics"
    / "wp889-owned-goty-sdl-gamepad-actions-v169-rpcs3"
)
DEFAULT_PROFILE = stage_wp860.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp860.DEFAULT_REFERENCE_AUDIT
EXPECTED_EBOOT_SHA256 = (
    "0233b424e2adc0b5dfe7cd2f95bd429898b1bd2b7d99295e0111ee41a2c5aefc"
)
THIRD_PERSON_DELAY_SECONDS = 5.0
SDL_GAMEPAD_SENTINEL_PATH = Path(
    "USRDIR/openmw/wp889-sdl-gamepad-actions.enabled"
)
SDL_GAMEPAD_SENTINEL_DATA = b"OPENMW_PS3_WP889_SDL_GAMEPAD_ACTIONS=1\n"
CONFIG_MARKER = "# WP-889 owner-only GOTY SDL gamepad action RPCS3 diagnostic."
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
        work_package="WP-889",
        purpose="owner-only full-GOTY SDL gamepad action certification in RPCS3",
        source_work_package="WP-889 v1.69 SDL gamepad and inventory blend runtime",
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        sound_enabled=True,
        sound_disable_scope=None,
        disable_idle_vanity=True,
        force_third_person_after_seconds=THIRD_PERSON_DELAY_SECONDS,
        additional_sentinel_files={
            SDL_GAMEPAD_SENTINEL_PATH: SDL_GAMEPAD_SENTINEL_DATA,
            stage_wp860.GAMEPLAY_PRESENTATION_SENTINEL_PATH:
                stage_wp860.GAMEPLAY_PRESENTATION_SENTINEL_DATA,
        },
        result_metadata={
            "compact_quaternion_keys_enabled": True,
            "deep_memory_telemetry_opt_in_enabled": False,
            "third_person_transition_automated": True,
            "third_person_transition_delay_seconds": THIRD_PERSON_DELAY_SECONDS,
            "sdl_gamepad_action_diagnostic_enabled": True,
            "sdl_gamepad_action_route": "ControllerManager -> BindingsManager -> OpenMW actions",
            "movement_action": "A_MoveForwardBackward",
            "movement_axis": "SDL_CONTROLLER_AXIS_LEFTY",
            "movement_duration_seconds": 0.5,
            "inventory_action": "A_Inventory",
            "inventory_button": "SDL_CONTROLLER_BUTTON_B",
            "premultiplied_inventory_preview_blend_enabled": True,
            "lua_control_writes_enabled": False,
            "direct_position_write_enabled": False,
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
