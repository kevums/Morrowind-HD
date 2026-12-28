#!/usr/bin/env python3
"""Create the owner-safe WP943 physical single-player engine-trace stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp942-owned-goty-engine-entry-trace-rpcs3"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "artifacts/diagnostics/wp943-single-player-engine-entry-trace-hardware",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256="f3433359f1a31057bfd69b04a4361b4aca60d06097bcb60abbb0b5e13d7f35a0",
        eboot_sha256="401426ffe943a369b120ce32bf80713fb1cf723335f42ffca71dea66f39d3cdd",
        config_sha256="e298f2bebf4183a3f79025f0aed180a4b7bdb7d4bc7972c2daeb016147fffb3f",
        work_package="WP-943",
        source_checkpoint="WP-942 working tree",
        source_work_package="WP-942",
        title="OpenMW PS3 WP943 SP ENGINE TRACE",
        version="01.77",
        param_xml=ROOT / "config/param-openmw-wp943-single-player-engine-trace.xml",
        rpcs3_evidence="reports/runtime/wp942-owned-goty-engine-entry-trace-rpcs3-0001",
        durable_confirmation_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt"
        ),
        durable_engine_trace="/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt",
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
