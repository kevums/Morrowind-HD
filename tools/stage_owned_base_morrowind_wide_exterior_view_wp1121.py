#!/usr/bin/env python3
"""Stage a same-EBOOT WP1121 town-view/marsh-view diagnostic pair."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1120-owned-base-morrowind-ground-cover-tier-rpcs3-v2"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1121-wide-exterior-view-nativepack-v1"
DEFAULT_CONTROL_ROOT = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-town-view-control-rpcs3-v1"
DEFAULT_REFINED_ROOT = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-marsh-view-rpcs3-v1"
SOURCE_RESULT_SHA256 = "ec724524b4488c23c0cd671472cfe6cdf40f9da52003323878625f4d04a83068"
SOURCE_MANIFEST_SHA256 = "43fbf15fcdcfd22cf9436b18fdafc31af51e50a51f8c47c54c85771ced90ed8d"
SOURCE_EBOOT_SHA256 = "411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5"
RAW_SHA256 = "b31f8c55f5d87d68625433b2c91ad74d1d9cfc06ef381189cf898bcf640483dc"
LINKED_SHA256 = "50b5c99acdd428fd04b9e1d40784340295cb77feabdd0530f82ac101f7451618"
EBOOT_SHA256 = "7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
VIEW_SENTINEL_PATH = Path("USRDIR/openmw/wp1121-wide-exterior-marsh-view.enabled")
VIEW_SENTINEL_PAYLOAD = b"WP-1121 points the existing stationary panorama route into the open southern marsh.\n"
TOWN_TARGET = (-10453.0, -71858.0)
MARSH_TARGET = (-10050.0, -75850.0)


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
            raise ValueError(f"WP-1121 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1120"
        and source_result.get("distant_ground_cover_mode") == "ground-cover"
        and source_result.get("distant_ground_cover_enabled") is True
        and source_result.get("wp1120_eboot_sha256") == SOURCE_EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1121 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 388:
        raise ValueError("WP-1121 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if VIEW_SENTINEL_PATH.as_posix() in source_entries:
        raise ValueError("WP-1121 view sentinel unexpectedly present in source")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1121 source file drifted: {relative}")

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
        marsh_view = mode == "marsh-view"
        if marsh_view:
            sentinel = stage / VIEW_SENTINEL_PATH
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(VIEW_SENTINEL_PAYLOAD)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        changed_payloads = [EBOOT_PATH.as_posix()]
        if marsh_view:
            expected_entries[VIEW_SENTINEL_PATH.as_posix()] = stage_wp770.sha256_file(
                stage / VIEW_SENTINEL_PATH
            )
            changed_payloads.append(VIEW_SENTINEL_PATH.as_posix())
        if output_entries != expected_entries:
            raise AssertionError("WP-1121 changed payloads beyond EBOOT and optional view sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        target = MARSH_TARGET if marsh_view else TOWN_TARGET
        result = dict(source_result)
        for key in (
            "wp1120_raw_openmw_sha256",
            "wp1120_linked_elf_sha256",
            "wp1120_eboot_sha256",
            "only_payload_changes_from_wp1119_control_source",
        ):
            result.pop(key, None)
        result.update(
            {
                "work_package": "WP-1121",
                "purpose": "Compare the existing town-facing panorama with an open southern marsh view to distinguish camera occlusion from absent exterior land and foliage",
                "source_stage_work_package": "WP-1120",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 389 if marsh_view else 388,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "wide_exterior_view_mode": mode,
                "wide_exterior_marsh_view_enabled": marsh_view,
                "wide_exterior_target_x": target[0],
                "wide_exterior_target_y": target[1],
                "same_panorama_route": True,
                "same_ground_cover_residency_policy": True,
                "same_eboot_pair": True,
                "diagnostic_only": True,
                "production_behavior_changed": False,
                "wp1120_ground_cover_result_preserved": True,
                "wp1121_raw_openmw_sha256": RAW_SHA256,
                "wp1121_linked_elf_sha256": LINKED_SHA256,
                "wp1121_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "ps3_opd_size_hex": "0x280578",
                "unsafe_extra_function_descriptors": 0,
                "only_payload_changes_from_wp1120_ground_cover_source": changed_payloads,
                "open_marsh_land_visible_claimed": False,
                "open_marsh_foliage_visible_claimed": False,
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
    parser.add_argument("--mode", choices=("town-control", "marsh-view"), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or (
        DEFAULT_REFINED_ROOT if args.mode == "marsh-view" else DEFAULT_CONTROL_ROOT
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
        f"WP1121_STAGE_COMPLETE mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
