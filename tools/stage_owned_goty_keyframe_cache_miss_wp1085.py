#!/usr/bin/env python3
"""Stage the WP1085 first-office-actor keyframe cache-miss trace."""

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
    "artifacts/diagnostics/wp1085-owned-goty-keyframe-cache-miss-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1085-keyframe-cache-miss-nativepack-v1"
SOURCE_RESULT_SHA256 = "e2535f3b3e74478fffd6d5dc8bb29a1c25a9dd34c5f070298da5249f717c72dc"
SOURCE_MANIFEST_SHA256 = "cf62097e9c4d9d4978de6e81b3c7d26863ca586d2868f77ed72b94b46f9d2f67"
SOURCE_EBOOT_SHA256 = "3f4a5c23e16474efc5b3bd175b999d026709b7f32e688fa16ddc7369b0676ff5"
RAW_OPENMW_SHA256 = "1b184c33caea1fdf25be89c29dd36347644bbc934b961a3d0be89ed6393687bf"
LINKED_ELF_SHA256 = "af85ce5b3588f0d0ea9d612461aa8a47b6e2f1f91aa7e00f39c19a3f88fcb173"
EBOOT_SHA256 = "259fcd65a7c89be5b1951af7f98b3699efff6700a0055ab196a8d6c2f1b115cc"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1085-linked.elf").resolve(strict=True)
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1085 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1068"
        and source_result["explicit_session_selector"] == "single-player"
        and source_result["single_player_first_image"]
        and not source_result["tes3mp_session_layer_compiled"]
        and source_result["optimized_loaded_image_bytes"] == 57_404_792
        and source_result["geometry_cache_capacity"] == 4096
        and source_result["texture_cache_capacity"] == 2048
        and source_result["known_exterior_world_blank_beyond_retained_corridor"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1085 source stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1085 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1085 source file drifted: {relative}")

    owned = stage_wp805.verify_owned_content(
        data_root.resolve(strict=True), profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True)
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
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError("WP-1085 differs from WP1068 beyond the EBOOT")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1085",
                "purpose": (
                    "decompose the first Census Office xbase_anim.kf cache miss "
                    "while retaining the early SceneManager cache clear"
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
                "wp1068_loaded_image_bytes": 57_404_792,
                "optimized_loaded_image_bytes": 57_408_720,
                "loaded_image_growth_vs_wp1068_bytes": 3_928,
                "inline_savres_branch_count": 0,
                "geometry_cache_capacity": 4096,
                "texture_cache_capacity": 2048,
                "resource_cache_capacity_reduced": False,
                "keyframe_cache_miss_trace_enabled": True,
                "keyframe_cache_miss_trace_actors": [
                    "chargen door guard", "chargen captain", "chargen class"
                ],
                "keyframe_cache_miss_trace_layers": [
                    "holder_allocation", "nif_file_allocation", "reader_construction",
                    "vfs_stream_acquisition", "raw_nif_parse", "keyframe_conversion",
                    "raw_nif_release", "cache_insertion", "retained_holder"
                ],
                "office_npc_cache_reclaim_enabled": True,
                "office_npc_cache_reclaim_actor": "chargen class",
                "office_npc_cache_reclaim_boundary": "after_required_npc_assembly",
                "office_scene_cache_only": True,
                "all_resource_managers_cleared": False,
                "live_clone_template_refs_preserved": True,
                "office_actors_suppressed": False,
                "actor_appearance_or_equipment_suppressed": False,
                "world_content_suppressed_for_optimization": False,
                "known_exterior_world_streaming_complete": False,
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
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        "WP1085_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
