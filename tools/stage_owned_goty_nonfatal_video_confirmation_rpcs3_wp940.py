#!/usr/bin/env python3
"""Stage WP-940 with owned GOTY data for the nonfatal video-confirmation gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp940-nonfatal-video-confirmation-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp940-owned-goty-nonfatal-video-confirmation-rpcs3"
EBOOT_SHA256 = "f86f93753a50e4c86bad57772614d85c3ae38545928d0b1408f66858c63d592b"
CONFIG_MARKER = "# WP-940 nonfatal video-confirmation RPCS3 gate."
CONFIG_SUFFIX = (
    stage_wp938.CONFIG_SUFFIX.replace(stage_wp938.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP938", "OpenMW PS3 WP940")
)
CONFIRMATION_TRACE = "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt"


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
        work_package="WP-940",
        purpose="owner-only GOTY nonfatal video-confirmation and cabin visibility gate",
        source_work_package="WP-939 physical post-transition confirmation evidence",
        source_checkpoint="3539b06",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        result_purpose="nonfatal video-confirmation RPCS3 gate",
        extra_result_metadata={
            "durable_video_confirmation_trace": CONFIRMATION_TRACE,
            "successful_native_transition_is_authoritative": True,
            "post_transition_confirmation_is_diagnostic": True,
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
