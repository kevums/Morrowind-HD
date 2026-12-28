#!/usr/bin/env python3
"""Stage the WP1063 single-player-first PPU footprint diagnostic."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1062-owned-goty-interior-transition-reclaim-rpcs3-v2"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1063-owned-goty-single-player-footprint-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1063-single-player-footprint-nativepack-v1"
)
SOURCE_RESULT_SHA256 = (
    "d2581304636125c713a165d8ddfde9fa3778cc3f2c4090c9995e428b2d222ac7"
)
SOURCE_MANIFEST_SHA256 = (
    "5c2a4e216fa8f916c68bcad6d6078b6611a68f96c5b1307c72279f620d43034e"
)
SOURCE_EBOOT_SHA256 = (
    "035048512143e029573d6f6d93512cdac8b905f2492570a31e84a174a298996c"
)
RAW_OPENMW_SHA256 = (
    "65ee587e20c38b85356b4dae62b449821f6bdd4af98bc9d038dba64ca21da809"
)
LINKED_ELF_SHA256 = (
    "e31e86be99e30d6807d650130016435db52d20ca3da1d08815f6e6a170008fa9"
)
EBOOT_SHA256 = (
    "f258491ec95664e05af4cbc2e75dc3d5f21cc336fe185401d1cfa1e2f7cefd98"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1055.sha256_file
    manifest_dict = stage_wp1055.manifest_dict
    stage_wp770 = stage_wp1055.stage_wp770
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (
        NATIVEPACK_ROOT / "openmw-wp1063-linked.elf"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1063 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1062"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["diagnostic_class_choice_enabled"]
        and source_result["interior_transition_reclaim_enabled"]
        and not source_result["known_exterior_world_streaming_complete"]
        and source_result[
            "known_exterior_world_blank_beyond_retained_corridor"
        ]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1063 source stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1063 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1063 source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1063 source file drifted: {relative}")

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

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError("WP-1063 differs from WP1062 beyond the EBOOT")
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1063",
                "purpose": (
                    "measure whether a single-player-only link and lazy legacy "
                    "diagnostic caches recover enough memory for the Census "
                    "Office without reducing game content"
                ),
                "source_work_package": "WP-1062",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "source_files": 377,
                "stage_files": 377,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "linked_imports": 585,
                "single_player_first_image": True,
                "tes3mp_session_layer_compiled": False,
                "tes3mp_symbols_present": False,
                "network_layer_expected": False,
                "legacy_diagnostic_program_caches_lazy": True,
                "legacy_diagnostic_program_cache_eager_instances": 0,
                "baseline_loaded_image_bytes": 59072412,
                "optimized_loaded_image_bytes": 57762944,
                "loaded_image_bytes_recovered": 1309468,
                "loaded_image_reduction_percent": 2.217,
                "world_content_suppressed_for_optimization": False,
                "known_exterior_world_streaming_complete": False,
                "known_exterior_world_blank_beyond_retained_corridor": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "owner_content_linked_not_copied": True,
                "payload_manifest_excludes_game_content": True,
                "only_payload_changes_from_wp1062": [EBOOT_PATH.as_posix()],
                "owned_content": owned,
            }
        )
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        building.rename(output_root)
        return result
    except Exception:
        if building.exists():
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp1052.DEFAULT_REFERENCE_AUDIT,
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
