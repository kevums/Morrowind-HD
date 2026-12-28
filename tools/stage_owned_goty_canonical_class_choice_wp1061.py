#!/usr/bin/env python3
"""Stage the WP1061 ordinary-controller canonical class-choice diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import stage_owned_goty_bounded_resource_cache_wp1060 as stage_wp1060
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1060-owned-goty-bounded-resource-cache-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1061-owned-goty-canonical-class-choice-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1061-canonical-class-choice-nativepack-v1"
)
SOURCE_RESULT_SHA256 = (
    "77d7045f6857e3acb613829aa478c3fb8c38565800c63341f2c19725963d5083"
)
SOURCE_MANIFEST_SHA256 = (
    "c08b7465105e62a3c1b781b1df517501ca6ecb734c0d29d547dd8db72fce68bc"
)
SOURCE_EBOOT_SHA256 = (
    "00f1e72b904737dfbd0c7d5ffd962794de4fb63e1064fc2e46ba67d18f174c17"
)
RAW_OPENMW_SHA256 = (
    "f64a412b7b1e13967e9d353921fed01656ba982f31389ceea669f80a573dd5bd"
)
LINKED_ELF_SHA256 = (
    "e237722237e8d58ef9f1158e2799f982f9a78b8d48a46ea00c33b2618c00650f"
)
EBOOT_SHA256 = (
    "1060155fca9cfa126d216105b5951278bb0a78967a3ebe483ab06f2d2e50e687"
)
MORROWIND_ESM_SHA256 = (
    "5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL = Path("USRDIR/openmw/wp1061-canonical-class-choice.enabled")
SENTINEL_DATA = b"wp1061-canonical-class-choice-v1\n"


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
        NATIVEPACK_ROOT / "openmw-wp1061-linked.elf"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    expected_hashes = (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    )
    for path, expected in expected_hashes:
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1061 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    required_files = {
        item["path"]: item["sha256"]
        for item in source_result["owned_content"]["required_goty_files"]
    }
    if not (
        source_result["work_package"] == "WP-1060"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["normal_new_game_sequence"]
        and source_result["diagnostic_race_selection_enabled"]
        and source_result["canonical_first_time_race_returns_to_world"]
        and source_result["chargen_collision_skeleton_preserved"]
        and source_result["bounded_resource_cache_lookup_enabled"]
        and required_files.get("Morrowind.esm") == MORROWIND_ESM_SHA256
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1061 source stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 376:
        raise ValueError("WP-1061 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1061 source already contains the class sentinel")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1061 source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1061 source file drifted: {relative}")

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
        (stage / SENTINEL).write_bytes(SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[SENTINEL.as_posix()] = hashlib.sha256(
            SENTINEL_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1061 differs from WP1060 beyond EBOOT and one sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1061",
                "purpose": (
                    "advance canonical single-player through the owned customs "
                    "door to the authored class-choice menu"
                ),
                "source_work_package": "WP-1060",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "source_files": 376,
                "stage_files": 377,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "linked_imports": 640,
                "diagnostic_class_choice_enabled": True,
                "diagnostic_route": (
                    "SDL controller axes/buttons through OpenMW input"
                ),
                "expected_customs_door_ref_id": "chargen customs door",
                "expected_customs_door_position": [
                    -9977.931641,
                    -72344.320313,
                    247.992996,
                ],
                "expected_class_npc_ref_id": "chargen class",
                "expected_class_npc_position": [
                    242.300842,
                    -111.058197,
                    211.015823,
                ],
                "expected_terminal_cell": (
                    "Seyda Neen, Census and Excise Office"
                ),
                "expected_terminal_gui_mode": "GM_Class",
                "expected_character_creation_stage": 2,
                "character_creation_completion_expected": False,
                "character_class_selection_expected": False,
                "customs_door_priority_enabled": True,
                "customs_door_preserved_during_chargen_preview": True,
                "expected_exterior_residents_during_preview": 20,
                "expected_collision_skeleton_residents": 17,
                "direct_player_position_write": False,
                "direct_teleport": False,
                "direct_gui_callback": False,
                "engine_console_used": False,
                "morrowind_esm_sha256": MORROWIND_ESM_SHA256,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "owner_content_linked_not_copied": True,
                "payload_manifest_excludes_game_content": True,
                "only_payload_changes_from_wp1060": [
                    EBOOT_PATH.as_posix(),
                    SENTINEL.as_posix(),
                ],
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
