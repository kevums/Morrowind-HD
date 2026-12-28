#!/usr/bin/env python3
"""Stage WP-944 with owned GOTY data for the engine-constructor trace gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp944-engine-constructor-trace-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp944-owned-goty-engine-constructor-trace-rpcs3"
EBOOT_SHA256 = "8af139c80f1ae181d79ac416ee41d762a60a766bb79f60ed12e83bfda4920d41"
CONFIG_MARKER = "# WP-944 engine-constructor trace RPCS3 gate."
CONFIG_SUFFIX = (
    stage_wp938.CONFIG_SUFFIX.replace(stage_wp938.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP938", "OpenMW PS3 WP944")
)
ENGINE_TRACE = "/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt"
CONSTRUCTOR_TRACE = "/dev_hdd0/tmp/openmw_ps3_wp944_engine_constructor_trace.txt"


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
        work_package="WP-944",
        purpose="owner-only GOTY engine-constructor trace and cabin visibility gate",
        source_work_package="WP-943 physical engine-construction XMB evidence",
        source_checkpoint="abfbabd",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        result_purpose="engine-constructor trace RPCS3 gate",
        extra_result_metadata={
            "durable_engine_entry_trace": ENGINE_TRACE,
            "durable_engine_constructor_trace": CONSTRUCTOR_TRACE,
            "required_constructor_stage": "allocation_complete",
            "physical_ps3_evidence": False,
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
