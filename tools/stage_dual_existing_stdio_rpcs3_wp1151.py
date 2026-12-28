#!/usr/bin/env python3
"""Stage WP1151 against RPCS3's installed OMWP00010 filesystem layout."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1149-durable-engine-trace-rpcs3-v1"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1151-dual-existing-stdio-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1151-dual-existing-stdio-nativepack-v1"
SOURCE_RESULT_SHA256 = (
    "084ac772591402b42ca77e8645b7f43caf1636f76dec597ee51f64685c011f5c"
)
SOURCE_MANIFEST_SHA256 = (
    "81235d975915a1aa89758fa06a47680a25e85dd548c311969d56f72c9d6450d7"
)
SOURCE_EBOOT_SHA256 = (
    "d2a1aceda68b630507cadd769a9da27e64bbe06e24f43b1e86541a29541f2671"
)
CONFIG_SHA256 = (
    "3a3011edc461d25c19d3834f9287bfa38f9603eb373c24412f586cd293d3f6a3"
)
EBOOT_SHA256 = (
    "1b2a2458472379e1fab2908188c51c97093cbf356c8cbd47ca73e200841269f7"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")


def build_stage(output_root: Path, data_root: Path, force: bool) -> dict[str, object]:
    output_root = stage_wp770.validate_output_root(output_root)
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    new_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    for path, digest in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (source_stage / CONFIG_PATH, CONFIG_SHA256),
        (new_eboot, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != digest:
            raise ValueError(f"WP1151 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1149-DURABLE-ENGINE-TRACE"
        and source_result.get("runtime_root")
        == "/dev_hdd0/game/OMWP00010/USRDIR"
        and source_result.get("single_player_first") is True
        and source_result.get("tes3mp_session_layer_compiled") is False
        and source_result.get("physical_ps3_evidence") is False
    ):
        raise ValueError("WP1151 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 381:
        raise ValueError("WP1151 source manifest shape drifted")
    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (building, output_root if force else None):
        if candidate is not None and candidate.exists():
            stage_wp805._remove_output_tree(candidate)
    if output_root.exists():
        raise FileExistsError(f"output already exists: {output_root}")

    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for digest, relative in entries:
            source = source_stage / relative
            if stage_wp770.sha256_file(source) != digest:
                raise ValueError(f"WP1151 source file drifted: {relative}")
            if relative == EBOOT_PATH:
                continue
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        shutil.copy2(new_eboot, stage / EBOOT_PATH)
        manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, manifest)
        output_entries = stage_wp770.parse_manifest(manifest)
        if len(output_entries) != len(entries):
            raise AssertionError("WP1151 changed the free payload file count")
        stage_wp805.create_directory_link(
            data_root.resolve(strict=True), stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1151-DUAL-EXISTING-STDIO-TRACE",
                "purpose": (
                    "mirror engine, parse, settings, and exception records "
                    "through proven stdio into two existing physical files"
                ),
                "source_work_package": "WP-1149-DURABLE-ENGINE-TRACE",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": len(output_entries),
                "payload_manifest_sha256": stage_wp770.sha256_file(manifest),
                "eboot_bytes": new_eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "config_sha256": CONFIG_SHA256,
                "raw_openmw_bytes": 94441616,
                "raw_openmw_sha256": (
                    "7005d454ab3be2edc4c9f6003d40f87100ca6e647e86068a30f92f1b3774747f"
                ),
                "ps3_opd_size_hex": "0x2805f0",
                "parse_options_variant": 1151,
                "sentinel_route_selection": False,
                "ps3_settings_reader": "c_file_to_memory_stream",
                "skip_main_menu": False,
                "direct_defaults_path": (
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin"
                ),
                "primary_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt"
                ),
                "secondary_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt"
                ),
                "trace_writer": "fopen_fwrite_fflush_fclose",
                "trace_destinations_preexisting_on_physical_ps3": True,
                "raw_lv2_trace_writer": False,
                "dedicated_parse_settings_exception_files": False,
                "physical_ps3_evidence": False,
                "rpcs3_installed_title_layout": True,
                "rpcs3_only": True,
                "release_behavior_changed": True,
                "tes3mp_session_layer_compiled": False,
                "single_player_first": True,
            }
        )
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        building.rename(output_root)
        return result
    except BaseException:
        if building.exists():
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(args.output_root, args.data_root, args.force)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
