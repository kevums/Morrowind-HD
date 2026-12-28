#!/usr/bin/env python3
"""Stage the base-Morrowind populated Seyda Neen readback diagnostic."""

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
    "artifacts/diagnostics/wp1089-owned-base-morrowind-office-route-readback-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1090-populated-exterior-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1090-owned-base-morrowind-populated-exterior-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "e0e361ed35b9652f1985ae8a4e7b004adba98c9d21e99e6942f9871c13b79c85"
SOURCE_MANIFEST_SHA256 = "0bacc4a7539a976e9577e6c35de1f1a40533953fcf941c3d002db4d3c194fa46"
SOURCE_EBOOT_SHA256 = "b61b619f7c15a2e90b05dd64c3552c070966af1720fe187e79cf8fdc2094a389"
RAW_OPENMW_SHA256 = "7a4ced4f55f7feb65c7886a22ef54fafc07978ca41b312782585a9e8705771f9"
LINKED_ELF_SHA256 = "e075b8cd451b570f6c484cbf3e101b7cbb14fc7fd3025c5965c6891a8e61c188"
EBOOT_SHA256 = "139d36fd19370371e403c83a5dcd755a3941109a15e456014017f522fb1b2395"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
POPULATED_EXTERIOR_SENTINEL = Path(
    "USRDIR/openmw/wp1090-populated-exterior.enabled"
)
POPULATED_EXTERIOR_SENTINEL_DATA = (
    b"WP-1090 base-Morrowind populated exterior readback diagnostic.\n"
)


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
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1090-linked.elf").resolve(strict=True)
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1090 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1089"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["registered_archives"] == ["Morrowind.bsa"]
        and source_result["office_readback_enabled"]
        and not source_result["final_expansion_support_claimed"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1090 source-stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 378:
        raise ValueError("WP-1090 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1090 source file drifted: {relative}")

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
        sentinel = stage / POPULATED_EXTERIOR_SENTINEL
        if sentinel.exists():
            raise AssertionError("WP-1090 populated-exterior sentinel already exists")
        sentinel.write_bytes(POPULATED_EXTERIOR_SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[POPULATED_EXTERIOR_SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1090 changed unexpected payloads")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1090",
                "purpose": (
                    "prioritize and batch nearby visible exterior references after "
                    "race selection, then capture Seyda Neen at the real customs door"
                ),
                "source_work_package": "WP-1068",
                "source_stage_work_package": "WP-1089",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 379,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "optimized_loaded_image_bytes": 57_413_544,
                "loaded_image_growth_vs_wp1089_bytes": 2_368,
                "office_readback_enabled": False,
                "populated_exterior_enabled": True,
                "populated_exterior_activation_budget": 8,
                "populated_exterior_visible_scenery_priority": True,
                "populated_exterior_activation_radius": 2048.0,
                "populated_exterior_memory_floor_bytes": 8 * 1024 * 1024,
                "initial_collision_safe_resident_cap_unchanged": True,
                "expected_exterior_residents_during_preview": 20,
                "expected_collision_skeleton_residents": 17,
                "populated_exterior_readback_enabled": True,
                "populated_exterior_readback_point": "focused chargen customs door",
                "populated_exterior_readback_ready_marker": (
                    "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_ready.txt"
                ),
                "populated_exterior_readback_image": (
                    "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_frame.ppm"
                ),
                "base_morrowind_only": True,
                "registered_content": ["Morrowind.esm"],
                "registered_archives": ["Morrowind.bsa"],
                "final_expansion_support_claimed": False,
                "full_exterior_grid_claimed": False,
                "correct_exterior_rendering_claimed": False,
                "diagnostic_profile_only": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
                "only_payload_changes_from_wp1089": [
                    EBOOT_PATH.as_posix(), POPULATED_EXTERIOR_SENTINEL.as_posix()
                ],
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
        "--reference-audit",
        type=Path,
        default=stage_wp1052.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        "WP1090_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
