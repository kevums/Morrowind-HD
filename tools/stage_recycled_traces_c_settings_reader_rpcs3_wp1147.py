#!/usr/bin/env python3
"""Stage WP1147 against RPCS3's installed OMWP00010 filesystem layout."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1145-direct-installed-settings-rpcs3-v1"
OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1147-recycled-traces-c-settings-reader-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1147-recycled-traces-c-settings-reader-nativepack-v1"
)
SOURCE_RESULT_SHA256 = (
    "f1d0a87a11534b5b1fec8da81334f1a1775836ff4f64f681326afe92d1f2c351"
)
SOURCE_MANIFEST_SHA256 = (
    "de24a854475decc9b8b5a28da31280c35930ab14a2777c74d609419626ad0e84"
)
SOURCE_EBOOT_SHA256 = (
    "205c486905f134c7cf7673dbf8f7ef4527f562279b37194a5abefa056b825c5b"
)
CONFIG_SHA256 = (
    "3a3011edc461d25c19d3834f9287bfa38f9603eb373c24412f586cd293d3f6a3"
)
EBOOT_SHA256 = (
    "525a901243b763b8a78bb9a68926f9e95accb02089e534e0bb6953203d4b6f68"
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
            raise ValueError(f"WP1147 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1145-DIRECT-INSTALLED-SETTINGS"
        and source_result.get("runtime_root")
        == "/dev_hdd0/game/OMWP00010/USRDIR"
        and source_result.get("single_player_first") is True
        and source_result.get("tes3mp_session_layer_compiled") is False
        and source_result.get("physical_ps3_evidence") is False
    ):
        raise ValueError("WP1147 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 381:
        raise ValueError("WP1147 source manifest shape drifted")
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
                raise ValueError(f"WP1147 source file drifted: {relative}")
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
            raise AssertionError("WP1147 changed the free payload file count")
        stage_wp805.create_directory_link(
            data_root.resolve(strict=True), stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1147-RECYCLED-TRACES-C-SETTINGS-READER",
                "purpose": (
                    "read PS3 settings through the proven C runtime and recycle "
                    "known-writable physical trace filenames"
                ),
                "source_work_package": "WP-1145-DIRECT-INSTALLED-SETTINGS",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": len(output_entries),
                "payload_manifest_sha256": stage_wp770.sha256_file(manifest),
                "eboot_bytes": new_eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "config_sha256": CONFIG_SHA256,
                "raw_openmw_bytes": 94441568,
                "raw_openmw_sha256": (
                    "e7f8717d8d612404b3d1b30416e031927fd21f35cb8f7df8828373321cd27d53"
                ),
                "ps3_opd_size_hex": "0x2805d8",
                "parse_options_variant": 1147,
                "sentinel_route_selection": False,
                "ps3_settings_reader": "c_file_to_memory_stream",
                "skip_main_menu": False,
                "direct_defaults_path": (
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin"
                ),
                "durable_parse_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp951_parse_options_trace.txt"
                ),
                "durable_settings_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt"
                ),
                "durable_settings_path_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt"
                ),
                "durable_exception_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp951_exception.txt"
                ),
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
