#!/usr/bin/env python3
"""Create one owner-safe WP951-WP953 physical parse-options batch stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp950-owned-goty-parse-options-batch-rpcs3"
BASE_SENTINELS = stage_wp939.EXPECTED_SENTINELS
EBOOT_SHA256 = "b6159b8177d00c9c30c5a00d49838f516a01e6fe4961e234d09363dea6c93d07"
VARIANTS = {
    "wp951": {
        "work_package": "WP-951",
        "source_manifest_sha256": "30911fa211cd278bad30a10080ca9f014e6359245f216a043be0f3f617af2fde",
        "config_sha256": "acd0b43fa5e5fd0bdbce8c8a5dbde082e82475221d0945b33c242f6e90d4eff5",
        "sentinel": Path("USRDIR/openmw/wp951-parse-trace.enabled"),
        "title": "OpenMW PS3 WP951 SP PARSE TRACE",
        "version": "01.81",
        "param_xml": "param-openmw-wp951-single-player-parse-trace.xml",
        "rpcs3_evidence": "reports/runtime/wp951-owned-goty-parse-options-rpcs3-0001",
    },
    "wp952": {
        "work_package": "WP-952",
        "source_manifest_sha256": "65a311f234d32a32b25882b2a0f6229607881c19dff7ead6763bd7744ca98a19",
        "config_sha256": "bba444133a84e4165c0db07e9d342cbdf64d06e94f3e513d3ef88616b35cfbda",
        "sentinel": Path("USRDIR/openmw/wp952-explicit-runtime-paths.enabled"),
        "title": "OpenMW PS3 WP952 SP EXPLICIT PATHS",
        "version": "01.82",
        "param_xml": "param-openmw-wp952-single-player-explicit-runtime-paths.xml",
        "rpcs3_evidence": "reports/runtime/wp952-owned-goty-parse-options-rpcs3-0001",
        "runtime_log": "/dev_hdd0/tmp/openmw-wp952.log",
    },
    "wp953": {
        "work_package": "WP-953",
        "source_manifest_sha256": "876e727fea501414b9cd1b88fe3badec16c9f8269d0aca8dfc3f51d3968297f8",
        "config_sha256": "98f63fc77af157a7ff41b91ed8cc2a64f8842072634a4735659c95c46197ff31",
        "sentinel": Path("USRDIR/openmw/wp953-tolerant-runtime-directories.enabled"),
        "title": "OpenMW PS3 WP953 SP TOLERANT DIRS",
        "version": "01.83",
        "param_xml": "param-openmw-wp953-single-player-tolerant-runtime-directories.xml",
        "rpcs3_evidence": "reports/runtime/wp953-owned-goty-parse-options-rpcs3-0001",
        "runtime_log": "/dev_hdd0/tmp/openmw-wp953.log",
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    name = args.variant
    variant = VARIANTS[name]
    output_root = args.output_root or ROOT / (
        f"artifacts/diagnostics/{name}-single-player-parse-options-hardware"
    )
    variant_number = int(name[2:])
    extra_metadata: dict[str, object] = {
        "parse_options_batch_variant": variant_number,
        "durable_parse_options_trace": (
            f"/dev_hdd0/tmp/openmw_ps3_{name}_parse_options_trace.txt"
        ),
        "durable_exception_trace": f"/dev_hdd0/tmp/openmw_ps3_{name}_exception.txt",
        "physical_hardware_result": "pending",
    }
    if "runtime_log" in variant:
        extra_metadata["durable_runtime_log"] = variant["runtime_log"]
    result = stage_wp939.build_stage(
        args.host_tools,
        output_root,
        args.force,
        source_root=SOURCE_ROOT / name,
        source_manifest_sha256=str(variant["source_manifest_sha256"]),
        eboot_sha256=EBOOT_SHA256,
        config_sha256=str(variant["config_sha256"]),
        work_package=str(variant["work_package"]),
        source_checkpoint="WP-950 working tree",
        source_work_package=str(variant["work_package"]) + " RPCS3 gate",
        title=str(variant["title"]),
        version=str(variant["version"]),
        param_xml=ROOT / "config" / str(variant["param_xml"]),
        rpcs3_evidence=str(variant["rpcs3_evidence"]),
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
        expected_sentinels=BASE_SENTINELS | {variant["sentinel"]},
        extra_result_metadata=extra_metadata,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
