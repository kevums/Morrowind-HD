#!/usr/bin/env python3
"""Stage the first reviewed native terrain-blend layer on WP1130."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = (
    ROOT
    / "artifacts/diagnostics/"
    "wp1130-owned-base-morrowind-compressed-view-distance-4096-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/"
    "wp1131-owned-base-morrowind-first-terrain-blend-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "f0e79beb9eabd91fd14563aff65b01021b3c239f02e3c5e880ee3a4eb243751b"
SOURCE_MANIFEST_SHA256 = "65856666ec0411db67ae725fe0f99de6548dddd6816876a38d0c903f36d2671b"
EBOOT_SHA256 = "33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL_PATH = Path("USRDIR/openmw/wp970-terrain-blend-native.enabled")
SENTINEL_BYTES = (
    b"WP-1131 promotes the reviewed first native terrain-blend layer on the "
    b"compressed 4096-unit single-player route.\n"
)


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
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1131 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1130"
        and source_result.get("candidate_viewing_distance") == 4096
        and source_result.get("compressed_texture_residency_enabled") is True
        and source_result.get("eboot_sha256") == EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1131 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 391:
        raise ValueError("WP-1131 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if SENTINEL_PATH.as_posix() in source_entries:
        raise ValueError("WP-1131 terrain-blend sentinel is already present")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1131 source file drifted: {relative}")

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
        sentinel = stage / SENTINEL_PATH
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(SENTINEL_BYTES)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[SENTINEL_PATH.as_posix()] = stage_wp770.sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1131 changed payloads beyond the first blend sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1131",
                "purpose": "Promote the reviewed first native terrain-blend layer on the compressed 4096-unit single-player panorama",
                "source_stage_work_package": "WP-1130",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 392,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "terrain_blend_first_layer_enabled": True,
                "terrain_blend_first_layer_contract_previously_reviewed": True,
                "terrain_blend_second_layer_enabled": False,
                "terrain_blend_third_layer_enabled": False,
                "terrain_blend_fourth_layer_enabled": False,
                "only_payload_changes_from_wp1130": [SENTINEL_PATH.as_posix()],
                "diagnostic_only": True,
                "release_behavior_promoted": False,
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
        f"WP1131_STAGE_COMPLETE output={args.output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
