#!/usr/bin/env python3
"""Create the owner-safe WP941 physical single-player confirmation stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp940-owned-goty-nonfatal-video-confirmation-rpcs3"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "artifacts/diagnostics/wp941-single-player-nonfatal-video-confirmation-hardware",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256="84dedb1493229d8b3f40f81dab373307c6a5e7960062364521a3814e53e167e9",
        eboot_sha256="f86f93753a50e4c86bad57772614d85c3ae38545928d0b1408f66858c63d592b",
        config_sha256="aef7a6a2f4fee067d2ad2a2aa8fd2e857de0f464951c0fce85a67cf721354917",
        work_package="WP-941",
        source_checkpoint="WP-940 working tree",
        source_work_package="WP-940",
        title="OpenMW PS3 WP941 SP VIDEO CONFIRM",
        version="01.76",
        param_xml=ROOT / "config/param-openmw-wp941-single-player-video-confirmation.xml",
        rpcs3_evidence="reports/runtime/wp940-owned-goty-nonfatal-video-confirmation-rpcs3-0002",
        durable_confirmation_trace=(
            "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt"
        ),
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
