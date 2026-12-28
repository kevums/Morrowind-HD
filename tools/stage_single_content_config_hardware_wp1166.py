#!/usr/bin/env python3
"""Create the owner-safe WP1166 single-content-config hardware stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1165-single-content-config-rpcs3"
)
OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1166-single-content-config-hardware"
)
SOURCE_MANIFEST_SHA256 = (
    "01ed5da334ecfb4caf41572cfe2bc74054fb01413c49c7fb0d4f15d21bf83896"
)
EBOOT_SHA256 = (
    "5e82d8941c736bce880f9a4ac3f7b60e3298c74550278449371a99913146ab28"
)
CONFIG_SHA256 = (
    "3a3011edc461d25c19d3834f9287bfa38f9603eb373c24412f586cd293d3f6a3"
)
MANAGED_USER_CONFIG_SHA256 = (
    "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b"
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
        work_package="WP-1166-HARDWARE",
        source_checkpoint="d4521af+wp1165",
        source_work_package="WP-1165-SINGLE-CONTENT-CONFIG",
        title="OpenMW PS3 WP1166 SINGLE CONTENT CONFIG",
        version="01.97",
        param_xml=(
            ROOT / "config/param-openmw-wp1166-single-content-config.xml"
        ),
        rpcs3_evidence=(
            "reports/runtime/wp1165-single-content-config-rpcs3-0002"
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
        expected_source_files=382,
        expected_sentinels=EXPECTED_SENTINELS,
        expected_session_selector=None,
        extra_result_metadata={
            "runtime_root": "/dev_hdd0/game/OMWP00010/USRDIR",
            "parse_options_variant": 1163,
            "pregame_gate_snapshot_schema": 3,
            "rsx_command_buffer_bytes": 1048576,
            "rsx_host_memory_bytes": 2097152,
            "video_confirmation_advisory": True,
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
            "managed_user_config_path": (
                "USRDIR/config/openmw/openmw.cfg"
            ),
            "managed_user_config_bytes": 1,
            "managed_user_config_sha256": MANAGED_USER_CONFIG_SHA256,
            "installation_content_declarations": 1,
            "user_content_declarations": 0,
            "content_file_ownership": "installation_config_only",
            "duplicate_content_abort_repaired": True,
            "eboot_unchanged_from_wp1163": True,
            "wp1164_v1_96_physical_result": "black_then_return_to_xmb",
            "wp1164_v1_96_failure": "duplicate_content_declaration",
            "physical_trace_cleanup_required": False,
            "physical_hardware_result": "pending",
        },
    )
    managed_config = args.output_root / (
        "stage/USRDIR/config/openmw/openmw.cfg"
    )
    if (
        managed_config.read_bytes() != b"\n"
        or stage_wp939.sha256_file(managed_config)
        != MANAGED_USER_CONFIG_SHA256
    ):
        raise AssertionError("WP1166 managed user config drifted")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
