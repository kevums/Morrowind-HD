#!/usr/bin/env python3
"""Create the owner-safe WP949 physical single-player SDL native-display stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp948-owned-goty-sdl-native-display-rpcs3"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "artifacts/diagnostics/wp949-single-player-sdl-native-display-hardware",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256="dcdb2437f4b9cc6a858c710979954aa17f942e20707254b78834a526a7f78a03",
        eboot_sha256="a310a8d8d7af4c5f1e9bdb9e2c0bcb554d3863711b87ef39ff0ee761df721128",
        config_sha256="8fa96ac85d0adabe121d9c1fd93d6517fd1c27efe68920737fc56219ab847ff4",
        work_package="WP-949",
        source_checkpoint="WP-948 working tree",
        source_work_package="WP-948",
        title="OpenMW PS3 WP949 SP SDL NATIVE DISPLAY",
        version="01.80",
        param_xml=(
            ROOT / "config/param-openmw-wp949-single-player-sdl-native-display.xml"
        ),
        rpcs3_evidence=(
            "reports/runtime/wp948-owned-goty-sdl-native-display-rpcs3-0001"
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
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
