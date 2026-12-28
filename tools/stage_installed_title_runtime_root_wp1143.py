#!/usr/bin/env python3
"""Stage WP1143 against RPCS3's installed OMWP00010 filesystem layout."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1142-owned-base-morrowind-native-menu-load-rpcs3-v1"
)
OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1143-installed-title-runtime-root-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1143-installed-title-runtime-root-nativepack-v1"
)
SOURCE_RESULT_SHA256 = (
    "0885a840be1020928aaf64da8599e82a25694e2432bd00b4704f20c79b850f59"
)
SOURCE_MANIFEST_SHA256 = (
    "0e0e654fb198694a1dd2985e27899a79dea49cd44724b1cd5503e37d7ec13860"
)
SOURCE_EBOOT_SHA256 = (
    "e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709"
)
SOURCE_CONFIG_SHA256 = (
    "2115d2ee69de7d3bfecda4c454661937ad9a962f44db862fae322dbe1ef383b1"
)
EBOOT_SHA256 = (
    "e4b86d41cd977a3f7ca76d1527b2abb50c724b1bca864d98ed68fd83bcec55e0"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")
INSTALLED_ROOT = "/dev_hdd0/game/OMWP00010/USRDIR"


def installed_config(source: str) -> str:
    """Replace the two remaining development-root data entries."""
    if source.count("/app_home") != 2:
        raise ValueError("WP1143 source config development-root count drifted")
    result = source.replace("/app_home", INSTALLED_ROOT)
    if "/app_home" in result or result.count(INSTALLED_ROOT) != 2:
        raise AssertionError("WP1143 installed config rewrite failed")
    return result + (
        "\n# WP-1143 installed-title runtime root.\n"
        f"# root={INSTALLED_ROOT}\n"
    )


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
        (source_stage / CONFIG_PATH, SOURCE_CONFIG_SHA256),
        (new_eboot, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != digest:
            raise ValueError(f"WP1143 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1142-NATIVE-MENU-LOAD"
        and source_result.get("single_player_first") is True
        and source_result.get("tes3mp_session_layer_compiled") is False
        and source_result.get("openmw_main_menu_authoritative") is True
        and source_result.get("physical_ps3_evidence") is False
    ):
        raise ValueError("WP1143 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 381:
        raise ValueError("WP1143 source manifest shape drifted")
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
                raise ValueError(f"WP1143 source file drifted: {relative}")
            if relative in (EBOOT_PATH, CONFIG_PATH):
                continue
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        shutil.copy2(new_eboot, stage / EBOOT_PATH)
        config = stage / CONFIG_PATH
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            installed_config(
                (source_stage / CONFIG_PATH).read_text(encoding="utf-8")
            ),
            encoding="utf-8",
            newline="\n",
        )
        manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, manifest)
        output_entries = stage_wp770.parse_manifest(manifest)
        if len(output_entries) != len(entries):
            raise AssertionError("WP1143 changed the free payload file count")
        stage_wp805.create_directory_link(
            data_root.resolve(strict=True), stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1143-INSTALLED-RUNTIME-ROOT",
                "purpose": (
                    "prove the current single-player native-menu image from "
                    "the installed OMWP00010 USRDIR root"
                ),
                "source_work_package": "WP-1142-NATIVE-MENU-LOAD",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": len(output_entries),
                "payload_manifest_sha256": stage_wp770.sha256_file(manifest),
                "eboot_bytes": new_eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "config_sha256": stage_wp770.sha256_file(config),
                "runtime_root": INSTALLED_ROOT,
                "development_app_home_references": 0,
                "durable_runtime_root_trace": (
                    "/dev_hdd0/tmp/"
                    "openmw_ps3_wp1143_installed_runtime_root.txt"
                ),
                "physical_hardware_target": True,
                "physical_ps3_evidence": False,
                "rpcs3_installed_title_layout": True,
                "rpcs3_only": True,
                "same_eboot_as_wp1141": False,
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
