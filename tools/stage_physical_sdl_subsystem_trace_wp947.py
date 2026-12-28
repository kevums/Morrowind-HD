#!/usr/bin/env python3
"""Create the owner-safe WP947 physical single-player SDL-subsystem trace stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp946-owned-goty-sdl-subsystem-trace-rpcs3"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "artifacts/diagnostics/wp947-single-player-sdl-subsystem-trace-hardware",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256="df892f32a20e409d441d88bd6e61304576b9dcfd67758be153a54417d1dfde99",
        eboot_sha256="93dfdee6c6aaa1d86fd79c03bfa063dfbac16644f859963b0c7851cd00835604",
        config_sha256="52d3fe98c80a2faacc70cbc9d8bf4f2fdbf9d77c4511b7486e19c9b57e0c003c",
        work_package="WP-947",
        source_checkpoint="WP-946 working tree",
        source_work_package="WP-946",
        title="OpenMW PS3 WP947 SP SDL SUBSYSTEM TRACE",
        version="01.79",
        param_xml=ROOT / "config/param-openmw-wp947-single-player-sdl-subsystem-trace.xml",
        rpcs3_evidence="reports/runtime/wp946-owned-goty-sdl-subsystem-trace-rpcs3-0002",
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
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
