#!/usr/bin/env python3
"""Create the owner-safe WP955 physical direct-default-settings stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp954-owned-goty-direct-default-settings-rpcs3"
)
VARIANT_SENTINEL = Path("USRDIR/openmw/wp954-direct-defaults.enabled")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / (
            "artifacts/diagnostics/wp955-single-player-direct-default-settings-hardware"
        ),
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = stage_wp939.build_stage(
        args.host_tools,
        args.output_root,
        args.force,
        source_root=SOURCE_ROOT,
        source_manifest_sha256=(
            "a79ee6a36751234d96fba049dce0f63ad904a5ac1b0974969ac9ededd73a3d84"
        ),
        eboot_sha256=(
            "a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2"
        ),
        config_sha256=(
            "bdcbaaf5a5e3e5726c1ad564cd4e22204b73d20be2836d6a2c324bcc0f811d5f"
        ),
        work_package="WP-955",
        source_checkpoint="68c2a16",
        source_work_package="WP-954",
        title="OpenMW PS3 WP955 SP DIRECT DEFAULTS",
        version="01.84",
        param_xml=(
            ROOT / "config/param-openmw-wp955-single-player-direct-default-settings.xml"
        ),
        rpcs3_evidence=(
            "reports/runtime/wp954-owned-goty-direct-default-settings-rpcs3-0001"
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
        expected_source_files=370,
        expected_sentinels=stage_wp939.EXPECTED_SENTINELS | {VARIANT_SENTINEL},
        extra_result_metadata={
            "parse_options_batch_variant": 954,
            "durable_parse_options_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp954_parse_options_trace.txt"
            ),
            "durable_exception_trace": "/dev_hdd0/tmp/openmw_ps3_wp954_exception.txt",
            "durable_defaults_settings_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp954_defaults_settings_trace.txt"
            ),
            "durable_runtime_log": "/dev_hdd0/tmp/openmw-wp954.log",
            "physical_hardware_result": "pending",
        },
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
