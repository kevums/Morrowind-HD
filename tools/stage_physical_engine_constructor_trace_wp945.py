#!/usr/bin/env python3
"""Create the owner-safe WP945 physical single-player constructor-trace stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp944-owned-goty-engine-constructor-trace-rpcs3"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "artifacts/diagnostics/wp945-single-player-engine-constructor-trace-hardware",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256="fac8b9a278efbe39c483e2b59791f0f15e1abc1564241dcdf4724a4c3a0771cf",
        eboot_sha256="8af139c80f1ae181d79ac416ee41d762a60a766bb79f60ed12e83bfda4920d41",
        config_sha256="8c7bfc448ddde07f902c02aa9dc435973dcb025a2c408a45d6b33706fabd2a0c",
        work_package="WP-945",
        source_checkpoint="WP-944 working tree",
        source_work_package="WP-944",
        title="OpenMW PS3 WP945 SP SDL INIT TRACE",
        version="01.78",
        param_xml=ROOT / "config/param-openmw-wp945-single-player-constructor-trace.xml",
        rpcs3_evidence="reports/runtime/wp944-owned-goty-engine-constructor-trace-rpcs3-0001",
        durable_confirmation_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt"
        ),
        durable_engine_trace="/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt",
        durable_constructor_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp944_engine_constructor_trace.txt"
        ),
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
