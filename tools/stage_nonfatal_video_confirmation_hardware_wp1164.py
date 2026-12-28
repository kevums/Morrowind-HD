#!/usr/bin/env python3
"""Create the owner-safe WP1164 nonfatal video-confirmation stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1163-nonfatal-pregame-video-confirmation-rpcs3"
)
OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1164-nonfatal-video-confirmation-hardware"
)
SOURCE_MANIFEST_SHA256 = (
    "f2306bde99cac0dbc7f31f7e099a06b55a1ca5fc1b7a54ee87cc1bd7444d15e8"
)
EBOOT_SHA256 = (
    "5e82d8941c736bce880f9a4ac3f7b60e3298c74550278449371a99913146ab28"
)
CONFIG_SHA256 = (
    "3a3011edc461d25c19d3834f9287bfa38f9603eb373c24412f586cd293d3f6a3"
)
SAVE_SHA256 = (
    "07c8dd42e2d728a291f64bb39e1dcbd0e08f607b64c4056d86c68d6236f00974"
)
EXPECTED_SENTINELS = {
    Path(f"USRDIR/openmw/{name}")
    for name in (
        "wp800-native-world-readback.enabled",
        "wp894-single-player.enabled",
        "wp954-direct-defaults.enabled",
        "wp957-graphics-quality.enabled",
        "wp968-terrain-base-opaque.enabled",
        "wp970-terrain-blend-native.enabled",
        "wp976-terrain-blend-second-layer.enabled",
        "wp977-terrain-blend-deep-census.enabled",
        "wp1053-osk-container-reservation.enabled",
        "wp1060-bounded-resource-cache.enabled",
        "wp1096-ubo-light-bridge.enabled",
        "wp1097-state-stack-ubo-light-bridge.enabled",
        "wp1098-leaf-ubo-light-binding.enabled",
        "wp1099-per-object-sun-handoff.enabled",
        "wp1134-terrain-blend-third-write-normals.enabled",
    )
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256=SOURCE_MANIFEST_SHA256,
        eboot_sha256=EBOOT_SHA256,
        config_sha256=CONFIG_SHA256,
        work_package="WP-1164-HARDWARE",
        source_checkpoint="8398006+wp1163",
        source_work_package=(
            "WP-1163-NONFATAL-PREGAME-VIDEO-CONFIRMATION"
        ),
        title="OpenMW PS3 WP1164 NONFATAL VIDEO CONFIRM",
        version="01.96",
        param_xml=(
            ROOT
            / "config/param-openmw-wp1164-nonfatal-video-confirmation.xml"
        ),
        rpcs3_evidence=(
            "reports/runtime/"
            "wp1163-nonfatal-pregame-video-confirmation-rpcs3-0001"
        ),
        durable_confirmation_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt"
        ),
        durable_engine_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt"
        ),
        durable_constructor_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp944_engine_constructor_trace.txt"
        ),
        durable_sdl_initialization_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp946_sdl_initialization_trace.txt"
        ),
        durable_sdl_video_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp948_sdl_video_trace.txt"
        ),
        expected_source_files=381,
        expected_sentinels=EXPECTED_SENTINELS,
        expected_session_selector=None,
        extra_result_metadata={
            "runtime_root": "/dev_hdd0/game/OMWP00010/USRDIR",
            "parse_options_variant": 1163,
            "pregame_gate_snapshot_schema": 3,
            "rsx_command_buffer_bytes": 1048576,
            "rsx_host_memory_bytes": 2097152,
            "video_confirmation_advisory": True,
            "video_confirmation_result_recorded": True,
            "video_confirmation_state_recorded": True,
            "video_confirmation_resolution_recorded": True,
            "openmw_main_menu_authoritative": True,
            "legacy_blue_selector_presented": False,
            "openmw_skip_menu": False,
            "openmw_new_game_automatic": False,
            "fixture_save_path": (
                "USRDIR/userdata/openmw/saves/player/Autosave.omwsave"
            ),
            "fixture_save_bytes": 16347,
            "fixture_save_sha256": SAVE_SHA256,
            "fixture_loaded_cell": "Unknown Shipwreck, Cabin",
            "tes3mp_session_layer_compiled": False,
            "single_player_first": True,
            "wp1162_v1_95_physical_result": "black_then_return_to_xmb",
            "wp1162_v1_95_boundary": (
                "post-configure video confirmation mismatch"
            ),
            "physical_trace_cleanup_required": False,
            "physical_hardware_result": "pending",
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
