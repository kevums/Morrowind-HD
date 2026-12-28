#!/usr/bin/env python3
"""Stage the WP954 owned-GOTY direct-default-settings RPCS3 gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp954-direct-default-settings-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp954-owned-goty-direct-default-settings-rpcs3"
)
EBOOT_SHA256 = "a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2"
SENTINEL = Path("USRDIR/openmw/wp954-direct-defaults.enabled")
CONFIG_MARKER = "# WP-954 direct default settings RPCS3 gate."


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    suffix = (
        stage_wp938.CONFIG_SUFFIX.replace(stage_wp938.CONFIG_MARKER, CONFIG_MARKER)
        .replace("OpenMW PS3 WP938", "OpenMW PS3 WP-954")
    )
    result = stage_wp938.build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
        work_package="WP-954",
        purpose="owner-only GOTY direct default-settings read RPCS3 gate",
        source_work_package="WP-951-WP-953 physical defaults.bin failure",
        source_checkpoint="e865712",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=suffix,
        config_marker=CONFIG_MARKER,
        result_purpose="direct fopen-backed defaults.bin validation",
        extra_result_metadata={
            "durable_parse_options_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp954_parse_options_trace.txt"
            ),
            "durable_exception_trace": "/dev_hdd0/tmp/openmw_ps3_wp954_exception.txt",
            "durable_defaults_settings_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp954_defaults_settings_trace.txt"
            ),
            "parse_options_batch_variant": 954,
            "physical_ps3_evidence": False,
        },
        additional_sentinel_files={
            SENTINEL: b"WP-954 direct fopen-backed defaults.bin validation.\n"
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
