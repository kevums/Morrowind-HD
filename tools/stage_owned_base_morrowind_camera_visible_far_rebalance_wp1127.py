#!/usr/bin/env python3
"""Stage the WP1127 camera-visible far-scenery rebalance from WP1125."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1125-owned-base-morrowind-near-mixed-detail-priority-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1127-camera-visible-far-rebalance-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1127-owned-base-morrowind-camera-visible-far-rebalance-rpcs3-v1"
SOURCE_RESULT_SHA256 = "bc188c5b66ef14825ced5d385d39ba614a3c28eaa411f72ea388a2a88ce00af1"
SOURCE_MANIFEST_SHA256 = "0d89437bb42e6cadde5a4ad7a6090a2a419b1edf028e7cf4a09b30a6ab3a12e1"
CONTROL_EBOOT_SHA256 = "3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3"
RAW_SHA256 = "4acc16fa35ace68c7ffab6bbf0a96027dea0ce861e2c2fe587a1930b980e6204"
LINKED_SHA256 = "a61127574632b8385e93b849df61009155509ac15d6be6f1a7fc64ba15bdecdd"
EBOOT_SHA256 = "8e114a6e3f22a663fcc6b4d69fdfdd8abfdf8267ed077689f6fdb278c3d185ef"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")


def manifest_dict(path: Path) -> dict[str, str]:
    return {relative.as_posix(): digest for digest, relative in stage_wp770.parse_manifest(path)}


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    native_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, CONTROL_EBOOT_SHA256),
        (native_eboot, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1127 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1125"
        and source_result.get("near_mixed_detail_first") is True
        and source_result.get("far_visible_scenery_second") is True
        and source_result.get("activation_memory_floor_bytes") == 8 * 1024 * 1024
        and source_result.get("exterior_active_grid_radius") == 1
        and source_result.get("wp1125_eboot_sha256") == CONTROL_EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1127 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 389:
        raise ValueError("WP-1127 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1127 source file drifted: {relative}")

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
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        shutil.copy2(native_eboot, stage / EBOOT_PATH)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError("WP-1127 changed payloads beyond EBOOT")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.pop("only_payload_changes_from_wp1121_marsh_source", None)
        result.update(
            {
                "work_package": "WP-1127",
                "purpose": "Rebalance bounded far scenery toward the camera without lowering the PS3 memory floor",
                "source_stage_work_package": "WP-1125",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 389,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "camera_visible_far_priority_release_default": True,
                "camera_view_half_angle_radians": 0.75,
                "camera_retention_half_angle_radians": 1.0,
                "camera_view_hysteresis_radians": 0.25,
                "camera_view_rebalance_enabled": True,
                "camera_view_rebalance_requires_stationary_settling": True,
                "camera_view_rebalance_resident_threshold": 160,
                "camera_view_rebalance_retirement_budget": 8,
                "camera_view_rebalance_requires_missing_in_view": True,
                "camera_view_rebalance_requires_resident_outside_retention": True,
                "near_mixed_detail_first": True,
                "far_visible_scenery_second": True,
                "activation_budget": 8,
                "activation_memory_floor_bytes": 8 * 1024 * 1024,
                "activation_memory_floor_lowered": False,
                "distance_retirement_policy_preserved": True,
                "exterior_active_grid_radius": 1,
                "expected_control_in_view_far_references": 39,
                "expected_control_capture_residents": 168,
                "expected_control_near_missing": 2,
                "expected_control_in_view_far_residents": 24,
                "expected_control_in_view_far_missing": 15,
                "expected_control_resident_outside_retention": 15,
                "control_wp1125_eboot_sha256": CONTROL_EBOOT_SHA256,
                "production_behavior_changed": True,
                "diagnostic_only": False,
                "wp1127_raw_openmw_sha256": RAW_SHA256,
                "wp1127_linked_elf_sha256": LINKED_SHA256,
                "wp1127_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "ps3_opd_size_hex": "0x2805c0",
                "unsafe_extra_function_descriptors": 0,
                "only_payload_changes_from_wp1125": [EBOOT_PATH.as_posix()],
                "broad_world_complete": False,
                "single_player_start_to_visible_world_gate_complete": False,
                "tes3mp_start_to_visible_world_gate_complete": False,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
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
        f"WP1127_STAGE_COMPLETE output={args.output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
