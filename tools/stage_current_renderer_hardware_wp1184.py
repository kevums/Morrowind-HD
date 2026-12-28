#!/usr/bin/env python3
"""Create the owner-safe WP1184 current-renderer hardware stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1184-current-renderer-rpcs3-source"
)
OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1184-current-renderer-hardware-save-safe"
)
SOURCE_MANIFEST_SHA256 = (
    "56fbaf3311c81f681b397f89b3c5c095b5301e70f3c024e519f29d310b562e0b"
)
EBOOT_SHA256 = (
    "4b111e5f449abe9be9814798f13185ca47e99804bd685a20a1f420d54083dd1f"
)
CONFIG_SHA256 = (
    "1448259e98321df59f7ef0695db174ef8fd2567815d79d41b10fdded74bf0231"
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
        "wp1054-canonical-name-commit.enabled",
        "wp1055-canonical-race-traversal.enabled",
        "wp1059-canonical-race-selection.enabled",
        "wp1061-canonical-class-choice.enabled",
        "wp1181-canonical-chargen-completion.enabled",
        "wp1182-post-chargen-visible-ui.enabled",
    )
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    result = stage_wp939.build_stage(
        args.host_tools,
        output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256=SOURCE_MANIFEST_SHA256,
        eboot_sha256=EBOOT_SHA256,
        config_sha256=CONFIG_SHA256,
        work_package="WP-1184-HARDWARE",
        source_checkpoint="420538e+renderer-baseline-fix",
        source_work_package="WP-1182-POST-CHARGEN-VISIBLE-UI",
        title="OpenMW PS3 WP1184 CURRENT RENDERER",
        version="02.02",
        param_xml=(
            ROOT
            / "config/param-openmw-wp1184-current-renderer-hardware.xml"
        ),
        rpcs3_evidence=(
            "reports/runtime/wp1183-ordinary-save-reload-rpcs3-0020-v8"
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
        expected_source_files=388,
        expected_sentinels=EXPECTED_SENTINELS,
        expected_session_selector=None,
        extra_result_metadata={
            "runtime_root": "/dev_hdd0/game/OMWP00010/USRDIR",
            "openmw_main_menu_authoritative": True,
            "legacy_blue_selector_presented": False,
            "openmw_skip_menu": False,
            "openmw_new_game_automatic": False,
            "single_player_first": True,
            "tes3mp_session_layer_compiled": False,
            "renderer_baseline_preserved": True,
            "production_renderer_sentinel_count": 15,
            "canonical_route_sentinel_count": 6,
            "candidate_viewing_distance": 4096,
            "compressed_texture_residency_enabled": True,
            "bounded_simple_water_preserved": True,
            "terrain_base_opaque_enabled": True,
            "terrain_blend_submitted_expected": 62,
            "existing_save_files_preserved": True,
            "physical_hardware_result": "pending",
        },
    )
    fixture = output_root / "stage/USRDIR/userdata/openmw/saves/player/Autosave.omwsave"
    if not fixture.is_file():
        raise AssertionError("WP1184 source fixture was not present for exclusion")
    fixture.unlink()
    entries = stage_wp939.manifest_for(output_root / "stage")
    manifest = output_root / "PAYLOAD-SHA256SUMS"
    manifest.write_text(
        "".join(
            f"{digest}  ./{relative.as_posix()}\n"
            for digest, relative in entries
        ),
        encoding="utf-8",
        newline="\n",
    )
    result.update(
        {
            "stage_files": len(entries),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "fixture_save_excluded_from_update": True,
        }
    )
    (output_root / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
