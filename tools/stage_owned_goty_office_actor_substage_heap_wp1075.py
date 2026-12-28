#!/usr/bin/env python3
"""Stage the WP1075 single-player Census Office actor-substage diagnostic."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1068-owned-goty-stage2-cold-size-rpcs3-v1"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1075-owned-goty-office-actor-substage-heap-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1075-office-actor-substage-heap-nativepack-v1"
)
SOURCE_RESULT_SHA256 = (
    "e2535f3b3e74478fffd6d5dc8bb29a1c25a9dd34c5f070298da5249f717c72dc"
)
SOURCE_MANIFEST_SHA256 = (
    "cf62097e9c4d9d4978de6e81b3c7d26863ca586d2868f77ed72b94b46f9d2f67"
)
SOURCE_EBOOT_SHA256 = (
    "3f4a5c23e16474efc5b3bd175b999d026709b7f32e688fa16ddc7369b0676ff5"
)
RAW_OPENMW_SHA256 = (
    "c171e090d2e7dcf89a5064415e3c59e963846d2d726009023c66446b88c68605"
)
LINKED_ELF_SHA256 = (
    "ce02b2ea13994457dc40abfe2ede622d92fda39b9126b23cecb72986002e9cb5"
)
EBOOT_SHA256 = (
    "fdb27b1b8a40d41ad365bcceaee41d5855d0fb7aca97d78111d01e36d1002a1f"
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
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1075-linked.elf").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1075 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1068"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["single_player_first_image"]
        and not source_result["tes3mp_session_layer_compiled"]
        and source_result["selective_cold_size_stage2"]
        and source_result["optimized_loaded_image_bytes"] == 57_404_792
        and source_result["geometry_cache_capacity"] == 4096
        and source_result["texture_cache_capacity"] == 2048
        and not source_result["resource_cache_capacity_reduced"]
        and source_result["known_exterior_world_blank_beyond_retained_corridor"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1075 source stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1075 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1075 source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1075 source file drifted: {relative}")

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
            raise AssertionError("WP-1075 differs from WP1068 beyond the EBOOT")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1075",
                "purpose": (
                    "decompose the three dominant Census Office actor insertions "
                    "before choosing a memory optimization"
                ),
                "source_work_package": "WP-1068",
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
                "cmake_build_type": "Release",
                "whole_engine_minsizerel": False,
                "minsizerel_engine_image": False,
                "selective_cold_size": True,
                "selective_cold_size_stage2": True,
                "selective_cold_size_stage3": False,
                "total_size_optimized_translation_units": 367,
                "hot_renderer_world_input_lua_scheduler_release_o3": True,
                "inline_savres_branch_count": 0,
                "wp1068_loaded_image_bytes": 57_404_792,
                "optimized_loaded_image_bytes": 57_407_136,
                "loaded_image_growth_vs_wp1068_bytes": 2_344,
                "lazy_native_resource_cache_storage": False,
                "native_resource_cache_container": "embedded std::array",
                "geometry_cache_capacity": 4096,
                "texture_cache_capacity": 2048,
                "resource_cache_capacity_reduced": False,
                "office_actor_substage_heap_enabled": True,
                "office_actor_substage_heap_cell": (
                    "Seyda Neen, Census and Excise Office"
                ),
                "office_actor_substage_heap_targets": [
                    "chargen door guard",
                    "chargen captain",
                    "chargen class",
                ],
                "office_actor_substages": [
                    "duplicate_guard",
                    "model_and_rotation",
                    "rendering_insertion",
                    "node_rotation",
                    "mechanics_registration",
                    "ripple_emitter",
                    "looping_particles",
                    "physics_insertion",
                    "lua_notification",
                ],
                "office_actor_allocator_and_system_memory_traced": True,
                "office_actor_insertion_order_changed": False,
                "office_actors_suppressed": False,
                "world_content_suppressed_for_optimization": False,
                "known_exterior_world_streaming_complete": False,
                "known_exterior_world_blank_beyond_retained_corridor": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
                "owner_content_linked_not_copied": True,
                "payload_manifest_excludes_game_content": True,
                "only_payload_changes_from_wp1068": [EBOOT_PATH.as_posix()],
                "owned_content": owned,
            }
        )
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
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
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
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
    print(
        "WP1075_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
