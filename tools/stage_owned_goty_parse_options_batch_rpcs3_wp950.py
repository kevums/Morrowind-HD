#!/usr/bin/env python3
"""Stage the WP951-WP953 owned-GOTY parse-options hardware batch for RPCS3."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp950-parse-options-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp950-owned-goty-parse-options-batch-rpcs3"
)
EBOOT_SHA256 = "b6159b8177d00c9c30c5a00d49838f516a01e6fe4961e234d09363dea6c93d07"
VARIANTS = {
    "wp951": {
        "work_package": "WP-951",
        "sentinel": Path("USRDIR/openmw/wp951-parse-trace.enabled"),
        "purpose": "baseline parse-options trace and exception capture",
        "parse_trace": "/dev_hdd0/tmp/openmw_ps3_wp951_parse_options_trace.txt",
        "exception_trace": "/dev_hdd0/tmp/openmw_ps3_wp951_exception.txt",
    },
    "wp952": {
        "work_package": "WP-952",
        "sentinel": Path("USRDIR/openmw/wp952-explicit-runtime-paths.enabled"),
        "purpose": "explicit /app_home base and /dev_hdd0/tmp logging",
        "parse_trace": "/dev_hdd0/tmp/openmw_ps3_wp952_parse_options_trace.txt",
        "exception_trace": "/dev_hdd0/tmp/openmw_ps3_wp952_exception.txt",
    },
    "wp953": {
        "work_package": "WP-953",
        "sentinel": Path("USRDIR/openmw/wp953-tolerant-runtime-directories.enabled"),
        "purpose": "explicit paths plus tolerant user and screenshot directories",
        "parse_trace": "/dev_hdd0/tmp/openmw_ps3_wp953_parse_options_trace.txt",
        "exception_trace": "/dev_hdd0/tmp/openmw_ps3_wp953_exception.txt",
    },
}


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

    results: dict[str, object] = {}
    for name, variant in VARIANTS.items():
        marker = f"# {variant['work_package']} parse-options batch RPCS3 gate."
        suffix = (
            stage_wp938.CONFIG_SUFFIX.replace(stage_wp938.CONFIG_MARKER, marker)
            .replace("OpenMW PS3 WP938", f"OpenMW PS3 {variant['work_package']}")
        )
        result = stage_wp938.build_stage(
            args.source_stage,
            args.eboot,
            args.output_root / name,
            args.data_root,
            args.profile,
            args.reference_audit,
            args.force,
            work_package=str(variant["work_package"]),
            purpose=(
                "owner-only GOTY parse-options batch: " + str(variant["purpose"])
            ),
            source_work_package="WP-949 physical parse-options exception evidence",
            source_checkpoint="ac4ead5",
            expected_eboot_sha256=EBOOT_SHA256,
            config_suffix=suffix,
            config_marker=marker,
            result_purpose=str(variant["purpose"]),
            extra_result_metadata={
                "durable_parse_options_trace": variant["parse_trace"],
                "durable_exception_trace": variant["exception_trace"],
                "parse_options_batch_variant": int(name[2:]),
                "physical_ps3_evidence": False,
            },
            additional_sentinel_files={
                variant["sentinel"]: (
                    f"{variant['work_package']} {variant['purpose']}.\n".encode("utf-8")
                )
            },
        )
        results[name] = result

    print(json.dumps(results, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
