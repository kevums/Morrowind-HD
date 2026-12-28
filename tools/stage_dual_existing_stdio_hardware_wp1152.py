#!/usr/bin/env python3
"""Create the owner-safe WP1152 dual-existing-stdio hardware stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1151-dual-existing-stdio-rpcs3-v1"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1152-dual-existing-stdio-hardware"
SOURCE_MANIFEST_SHA256 = (
    "835146de6872e8325d21444537942598291fd1546b8b2ace7df9724a4534bb91"
)
EBOOT_SHA256 = (
    "1b2a2458472379e1fab2908188c51c97093cbf356c8cbd47ca73e200841269f7"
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
        work_package="WP-1152-HARDWARE",
        source_checkpoint="c459ed6+wp1151",
        source_work_package="WP-1151-DUAL-EXISTING-STDIO-TRACE",
        title="OpenMW PS3 WP1152 STDIO TRACE",
        version="01.90",
        param_xml=ROOT / "config/param-openmw-wp1152-dual-existing-stdio-trace.xml",
        rpcs3_evidence="reports/runtime/wp1151-dual-existing-stdio-rpcs3-0001",
        durable_confirmation_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt"
        ),
        durable_engine_trace="/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt",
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
            "development_app_home_references": 0,
            "parse_options_variant": 1151,
            "sentinel_route_selection": False,
            "ps3_settings_reader": "c_file_to_memory_stream",
            "primary_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt"
            ),
            "secondary_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt"
            ),
            "trace_writer": "fopen_fwrite_fflush_fclose",
            "trace_destinations_preexisting_on_physical_ps3": True,
            "raw_lv2_trace_writer": False,
            "dedicated_parse_settings_exception_files": False,
            "openmw_main_menu_authoritative": True,
            "legacy_blue_selector_presented": False,
            "openmw_skip_menu": False,
            "openmw_new_game_automatic": False,
            "expected_user_action": "select Load from the authentic title menu",
            "fixture_save_path": (
                "USRDIR/userdata/openmw/saves/player/Autosave.omwsave"
            ),
            "fixture_save_bytes": 16347,
            "fixture_save_sha256": SAVE_SHA256,
            "fixture_loaded_cell": "Unknown Shipwreck, Cabin",
            "tes3mp_session_layer_compiled": False,
            "single_player_first": True,
            "wp1150_v1_89_physical_result": "black_then_return_to_xmb",
            "wp1150_raw_lv2_trace_writer_physical_result": "failed",
            "physical_trace_cleanup_required": False,
            "physical_hardware_result": "pending",
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
