#!/usr/bin/env python3
"""Stage a same-EBOOT WP1119 structure control/natural-landmark pair."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1118-owned-base-morrowind-distant-structure-control-rpcs3-v4"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1119-distant-natural-landmark-nativepack-v2"
DEFAULT_CONTROL_ROOT = ROOT / "artifacts/diagnostics/wp1119-owned-base-morrowind-natural-landmark-control-rpcs3-v2"
DEFAULT_REFINED_ROOT = ROOT / "artifacts/diagnostics/wp1119-owned-base-morrowind-natural-landmark-tier-rpcs3-v2"
SOURCE_RESULT_SHA256 = "82908526f388fce6f9d04fce89cff5c8e01d5dae83242d578f4dbfd4989f5c23"
SOURCE_MANIFEST_SHA256 = "edb6e2ffdec18f728a6e99a452f04983dc9376657464ce5b1330984868c3a7bc"
SOURCE_EBOOT_SHA256 = "0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15"
RAW_SHA256 = "2ee4806b0ad8311b4b8a4d409db9fbb41b6153364e7c141e01222d7afb7c79e9"
LINKED_SHA256 = "7785f0ee5c7686527ae76786a8d564c310c0cac4dd50a26a19217f8d0b7eb57e"
EBOOT_SHA256 = "2657b8baf96adb68b79e817bc29928a8c6a58b9144196e9aa6d6975d6fa186ff"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
STRUCTURE_SENTINEL_PATH = Path("USRDIR/openmw/wp1118-distant-structure-tier.enabled")
STRUCTURE_SENTINEL_PAYLOAD = b"WP-1119 structure-only same-EBOOT control.\n"
NATURAL_SENTINEL_PATH = Path("USRDIR/openmw/wp1117-wide-horizon-visible-scenery.enabled")
NATURAL_SENTINEL_PAYLOAD = b"WP-1119 enables only distant structures, Bitter Coast trees, and terrain rocks.\n"


def manifest_dict(path: Path) -> dict[str, str]:
    return {relative.as_posix(): digest for digest, relative in stage_wp770.parse_manifest(path)}


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
    mode: str,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    native_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (native_eboot, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1119 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1118"
        and source_result.get("distant_structure_tier_mode") == "control"
        and source_result.get("distant_structure_tier_enabled") is False
        and source_result.get("bounded_simple_water_preserved") is True
        and source_result.get("stationary_local_settling_preserved") is True
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1119 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1119 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for sentinel in (STRUCTURE_SENTINEL_PATH, NATURAL_SENTINEL_PATH):
        if sentinel.as_posix() in source_entries:
            raise ValueError(f"WP-1119 sentinel unexpectedly present in source: {sentinel}")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1119 source file drifted: {relative}")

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
        natural = mode == "natural-landmarks"
        sentinel_path = NATURAL_SENTINEL_PATH if natural else STRUCTURE_SENTINEL_PATH
        sentinel_payload = NATURAL_SENTINEL_PAYLOAD if natural else STRUCTURE_SENTINEL_PAYLOAD
        sentinel = stage / sentinel_path
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(sentinel_payload)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[sentinel_path.as_posix()] = stage_wp770.sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1119 changed payloads beyond EBOOT and selected sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        for key in (
            "wp1118_raw_openmw_sha256",
            "wp1118_linked_elf_sha256",
            "wp1118_eboot_sha256",
        ):
            result.pop(key, None)
        result.update(
            {
                "work_package": "WP-1119",
                "purpose": "Test whether bounded distant Bitter Coast trees and terrain rocks close the exterior landmark gap without admitting small flora, clutter, lights, or actors",
                "source_stage_work_package": "WP-1118",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 388,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "distant_natural_landmark_mode": mode,
                "distant_natural_landmark_enabled": natural,
                "distant_structure_control_enabled": not natural,
                "distant_activation_radius": 4096,
                "distant_retirement_radius": 4608,
                "distant_resident_target": 160 if natural else 152,
                "distant_base_radius": 2048,
                "distant_far_memory_floor_bytes": 8 * 1024 * 1024 if natural else 12 * 1024 * 1024,
                "distant_near_memory_floor_bytes": 8 * 1024 * 1024,
                "distant_activation_budget": 8,
                "distant_armed_after_chargen_resume": True,
                "natural_landmark_allowed_id_prefixes": ["flora_bc_tree_", "terrain_rock_"],
                "natural_landmark_record_type": "STAT",
                "natural_landmark_record_type_verified_from_owned_morrowind_esm": True,
                "wp1119_v1_container_assumption_rejected": True,
                "natural_landmark_structure_policy_preserved": True,
                "natural_landmark_small_flora_excluded": True,
                "natural_landmark_clutter_lights_actors_excluded": True,
                "same_eboot_pair": True,
                "diagnostic_only": True,
                "production_behavior_changed": False,
                "wp1118_structure_result_preserved_as_control": True,
                "bounded_simple_water_preserved": True,
                "stationary_local_settling_preserved": True,
                "wp1119_raw_openmw_sha256": RAW_SHA256,
                "wp1119_linked_elf_sha256": LINKED_SHA256,
                "wp1119_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "ps3_opd_size_hex": "0x280578",
                "unsafe_extra_function_descriptors": 0,
                "only_payload_changes_from_wp1118": [EBOOT_PATH.as_posix(), sentinel_path.as_posix()],
                "natural_landmark_gap_closed": False,
                "correct_broad_world_rendering_claimed": False,
                "full_exterior_streaming_claimed": False,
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
    parser.add_argument("--mode", choices=("structure-control", "natural-landmarks"), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or (
        DEFAULT_REFINED_ROOT if args.mode == "natural-landmarks" else DEFAULT_CONTROL_ROOT
    )
    result = build_stage(
        output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
        args.mode,
    )
    print(
        f"WP1119_STAGE_COMPLETE mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
