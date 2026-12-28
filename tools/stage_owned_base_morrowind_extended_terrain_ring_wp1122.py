#!/usr/bin/env python3
"""Stage the WP1122 5x5 LAND-ring probe from the accepted WP1121 marsh view."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-marsh-view-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1122-extended-terrain-ring-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1122-owned-base-morrowind-extended-terrain-ring-rpcs3-v1"
SOURCE_RESULT_SHA256 = "9a8c44ae9bb33a7dad0bc20dd8bfe20b8e0d3071aee37338f9135f64cbeda89a"
SOURCE_MANIFEST_SHA256 = "d2fdcb06b721365ba6578f7836f561e3ef6a3eb5b1e5cad0de9ff11b851ce59c"
CONTROL_EBOOT_SHA256 = "7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325"
RAW_SHA256 = "1c7b54cdd41d32e11f623ce58dbc8bebf1214ae60639283bddf66bf419d345ac"
LINKED_SHA256 = "a9fce2c276348cdf550ccae9538ae2113382cf681856f2d32efd5ec51b42b3dc"
EBOOT_SHA256 = "9a97a712690668434a358fb9ad5cca7d9032f7a8e6967e914fc93aeea0666064"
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
            raise ValueError(f"WP-1122 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1121"
        and source_result.get("wide_exterior_view_mode") == "marsh-view"
        and source_result.get("wide_exterior_marsh_view_enabled") is True
        and source_result.get("distant_ground_cover_mode") == "ground-cover"
        and source_result.get("wp1121_eboot_sha256") == CONTROL_EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1122 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 389:
        raise ValueError("WP-1122 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1122 source file drifted: {relative}")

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
            raise AssertionError("WP-1122 changed payloads beyond EBOOT")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        for key in (
            "wp1121_raw_openmw_sha256",
            "wp1121_linked_elf_sha256",
            "wp1121_eboot_sha256",
            "only_payload_changes_from_wp1120_ground_cover_source",
        ):
            result.pop(key, None)
        result.update(
            {
                "work_package": "WP-1122",
                "purpose": "Determine whether the pale open-marsh horizon follows the bounded 3x3 LAND grid by extending only the compiled terrain ring to 5x5",
                "source_stage_work_package": "WP-1121",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 389,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "terrain_ring_mode": "extended-5x5",
                "exterior_active_grid_radius": 2,
                "exterior_active_cell_capacity": 25,
                "neighbor_cell_initial_references": 0,
                "land_only_extension": True,
                "same_ground_cover_residency_policy": True,
                "same_open_marsh_view": True,
                "single_compile_time_constant_source_delta": True,
                "same_eboot_pair": False,
                "control_wp1121_eboot_sha256": CONTROL_EBOOT_SHA256,
                "diagnostic_only": True,
                "release_behavior_promoted": False,
                "production_behavior_changed": False,
                "wp1121_marsh_result_preserved_as_control": True,
                "wp1122_raw_openmw_sha256": RAW_SHA256,
                "wp1122_linked_elf_sha256": LINKED_SHA256,
                "wp1122_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "ps3_opd_size_hex": "0x280578",
                "unsafe_extra_function_descriptors": 0,
                "only_payload_changes_from_wp1121_marsh_source": [EBOOT_PATH.as_posix()],
                "pale_horizon_gap_closed": False,
                "extended_terrain_ring_safe": False,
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
        f"WP1122_STAGE_COMPLETE output={args.output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
