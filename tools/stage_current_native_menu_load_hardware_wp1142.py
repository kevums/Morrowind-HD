#!/usr/bin/env python3
"""Create the owner-safe WP1142 current native-menu Load hardware stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1142-owned-base-morrowind-native-menu-load-rpcs3-v1"
)
OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1142-current-native-menu-load-hardware"
)
SOURCE_MANIFEST_SHA256 = (
    "0e0e654fb198694a1dd2985e27899a79dea49cd44724b1cd5503e37d7ec13860"
)
EBOOT_SHA256 = (
    "e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709"
)
CONFIG_SHA256 = (
    "2115d2ee69de7d3bfecda4c454661937ad9a962f44db862fae322dbe1ef383b1"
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
        work_package="WP-1142-HARDWARE",
        source_checkpoint="2864106",
        source_work_package="WP-1142-NATIVE-MENU-LOAD",
        title="OpenMW PS3 WP1142 NATIVE MENU LOAD",
        version="01.85",
        param_xml=(
            ROOT / "config/param-openmw-wp1142-current-native-menu-load.xml"
        ),
        rpcs3_evidence=(
            "reports/runtime/"
            "wp1142-base-morrowind-native-menu-load-rpcs3-0002"
        ),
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
            "sdoj_scanout_invariants_already_incorporated": True,
            "sdoj_scanout_adr": (
                "docs/adr/0241-adopt-sdoj-conservative-scanout-before-openmw-menu.md"
            ),
            "durable_parse_options_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp954_parse_options_trace.txt"
            ),
            "durable_exception_trace": "/dev_hdd0/tmp/openmw_ps3_wp954_exception.txt",
            "durable_defaults_settings_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp954_defaults_settings_trace.txt"
            ),
            "durable_runtime_log": "/dev_hdd0/tmp/openmw-wp954.log",
            "physical_hardware_result": "pending",
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
