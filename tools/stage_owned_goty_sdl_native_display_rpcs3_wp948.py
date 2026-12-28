#!/usr/bin/env python3
"""Stage WP-948 with owned GOTY data for native-display SDL video validation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp948-sdl-native-display-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp948-owned-goty-sdl-native-display-rpcs3"
EBOOT_SHA256 = "a310a8d8d7af4c5f1e9bdb9e2c0bcb554d3863711b87ef39ff0ee761df721128"
CONFIG_MARKER = "# WP-948 native-display SDL video RPCS3 gate."
CONFIG_SUFFIX = (
    stage_wp938.CONFIG_SUFFIX.replace(stage_wp938.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP938", "OpenMW PS3 WP948")
)
SDL_SUBSYSTEM_TRACE = "/dev_hdd0/tmp/openmw_ps3_wp946_sdl_initialization_trace.txt"
SDL_VIDEO_TRACE = "/dev_hdd0/tmp/openmw_ps3_wp948_sdl_video_trace.txt"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp938.build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
        work_package="WP-948",
        purpose="owner-only GOTY native-display SDL video and cabin visibility gate",
        source_work_package="WP-947 physical SDL-video XMB evidence",
        source_checkpoint="8d1a2f1",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        result_purpose="native-display SDL video RPCS3 gate",
        extra_result_metadata={
            "durable_sdl_initialization_trace": SDL_SUBSYSTEM_TRACE,
            "durable_sdl_video_trace": SDL_VIDEO_TRACE,
            "required_sdl_video_stage": "video_init_complete",
            "physical_ps3_evidence": False,
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
