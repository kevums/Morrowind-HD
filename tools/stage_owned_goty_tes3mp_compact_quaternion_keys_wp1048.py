#!/usr/bin/env python3
"""Stage the WP1048 PS3 compact-quaternion-key TES3MP image."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_tes3mp_key_map_read_substage_trace_wp1047_v2 as stage_wp1047


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = stage_wp1047.DEFAULT_OUTPUT_ROOT
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1048-compact-quaternion-keys-nativepack-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1048-owned-goty-tes3mp-compact-quaternion-keys-rpcs3-v1"
)
DEFAULT_PROFILE = stage_wp1047.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1047.DEFAULT_REFERENCE_AUDIT
SOURCE_RESULT_SHA256 = (
    "a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef"
)
SOURCE_MANIFEST_SHA256 = (
    "846af81b676fdcb34d47d32ace209cf8aff8d48ccc264ed811886bbf2364e0b5"
)
SOURCE_EBOOT_SHA256 = stage_wp1047.EBOOT_SHA256
EBOOT_SHA256 = (
    "82c54d3bf56b7a6afc4ca94c07d65e71b062dbf8d4f666de2c968493ec878af4"
)
LINKED_ELF_SHA256 = (
    "cb78f82d027c5d048317add6c8c2e290ee6b24874c8973b733bcd3a9b02312a9"
)
OVERLAY_SHA256 = (
    "a70c08ac59b43fc0b8baa9f72814e65063ee855f13989c0ab01641420f6b53eb"
)
EXPECTED_FILES = 394
EBOOT_PATH = stage_wp1047.EBOOT_PATH


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest_dict(path: Path) -> dict[str, str]:
    return {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1048-linked.elf").resolve(
        strict=True
    )
    overlay = (
        ROOT
        / "overlays/openmw-0.51.0/wp1048-ps3-compact-quaternion-keys.patch"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1048 requires the exact accepted WP-1047 stage")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != "WP-1047":
        raise ValueError("WP-1047 source metadata drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1047 source manifest drifted")
    if sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-1047 source EBOOT drifted")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1048 EBOOT drifted")
    if sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1048 linked ELF drifted")
    if sha256_file(overlay) != OVERLAY_SHA256:
        raise ValueError("WP-1048 compact-key overlay drifted")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != EXPECTED_FILES:
        raise ValueError("WP-1047 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1047 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1047 source file drifted: {relative}")

    owned = stage_wp805.verify_owned_content(
        data_root.resolve(strict=True),
        profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True),
    )
    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (building, output_root if force else None):
        if candidate is not None and candidate.exists():
            stage_wp805._remove_output_tree(candidate)
    if output_root.exists():
        raise FileExistsError(f"output already exists: {output_root}")
    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for _, relative in entries:
            source = eboot if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != EXPECTED_FILES:
            raise AssertionError(f"WP-1048 stage file count drifted: {stage_files}")
        if any(
            path.suffix.casefold()
            in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
            for path in stage.rglob("*")
            if path.is_file()
        ):
            raise AssertionError("WP-1048 free stage contains game content")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = manifest_dict(source_manifest)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError("WP-1048 differs from WP-1047 beyond EBOOT.BIN")
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1048",
            "purpose": (
                "halve PS3 quaternion key storage while preserving the original "
                "32-bit NIF component precision"
            ),
            "source_checkpoint": "d6b0951+WP1048",
            "source_work_package": "WP-1047",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_eboot_sha256": SOURCE_EBOOT_SHA256,
            "source_files": EXPECTED_FILES,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / EBOOT_PATH).stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "linked_elf_import_count": 640,
            "overlay_sha256": OVERLAY_SHA256,
            "only_payload_change_from_wp1047": "replace USRDIR/EBOOT.BIN",
            "source_quaternion_components": "four IEEE-754 binary32 values",
            "openmw_osg_quaternion_components": "four binary64 values",
            "ps3_stored_quaternion_components": "four IEEE-754 binary32 values",
            "quaternion_key_element_bytes_before": 40,
            "quaternion_key_element_bytes_after": 20,
            "failing_record_key_count": 4994,
            "failing_record_payload_bytes_before": 199760,
            "failing_record_payload_bytes_after": 99880,
            "source_precision_discarded": False,
            "key_count_or_interpolation_changed": False,
            "wp1047_trace_retained": True,
            "explicit_session_selector": "tes3mp",
            "single_player_sentinel_present": False,
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "initial_cell": "Unknown Shipwreck, Cabin",
            "tes3mp_host": "192.168.7.5",
            "tes3mp_port": 25565,
            "shared_engine_renderer_input_display_content_identical": True,
            "tes3mp_extra_session_network_layer": True,
            "production_behavior_changed": True,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "physical_ps3_evidence": False,
        }
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(building, output_root)
        return result
    except BaseException:
        if building.exists():
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
