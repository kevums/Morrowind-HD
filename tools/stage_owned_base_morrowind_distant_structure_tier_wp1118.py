#!/usr/bin/env python3
"""Stage a same-EBOOT WP1118 control/structure-only distant tier pair."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1117-owned-base-morrowind-wide-horizon-control-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1118-distant-structure-tier-nativepack-v4"
DEFAULT_CONTROL_ROOT = ROOT / "artifacts/diagnostics/wp1118-owned-base-morrowind-distant-structure-control-rpcs3-v4"
DEFAULT_REFINED_ROOT = ROOT / "artifacts/diagnostics/wp1118-owned-base-morrowind-distant-structure-tier-rpcs3-v4"
SOURCE_RESULT_SHA256 = "64420e84fb018c6905afbc8dbeeac9bf970241a34c930bd4d5ef18f3f3fdc3d9"
SOURCE_MANIFEST_SHA256 = "143812e6642cc015884e2fed5412f2e1c1a53c1970df3b8683a927adc0d24676"
SOURCE_EBOOT_SHA256 = "4c0b6a6d3cff1d8e8185f4abccf15b2dbb95a019cc884187f6953adbfc16986e"
RAW_SHA256 = "9486fb588bb018a163a71ab8562b9a992c45bbb8e3b636be581be158e5764b94"
LINKED_SHA256 = "29f21c1fa2d2e8c08cb32ce0df170690e00f9ff650dbb60ccfd583ae395bf4e0"
EBOOT_SHA256 = "0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL_PATH = Path("USRDIR/openmw/wp1118-distant-structure-tier.enabled")
SENTINEL_PAYLOAD = b"WP-1118 extends only exterior structures beyond the 2048-unit near tier.\n"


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
            raise ValueError(f"WP-1118 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1117"
        and source_result.get("wide_horizon_visible_scenery_mode") == "control"
        and source_result.get("wide_horizon_visible_scenery_enabled") is False
        and source_result.get("bounded_simple_water_preserved") is True
        and source_result.get("stationary_local_settling_preserved") is True
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1118 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1118 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if SENTINEL_PATH.as_posix() in source_entries:
        raise ValueError("WP-1118 sentinel unexpectedly present in source")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1118 source file drifted: {relative}")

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
        refined = mode == "structure-tier"
        if refined:
            sentinel = stage / SENTINEL_PATH
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(SENTINEL_PAYLOAD)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if refined:
            expected_entries[SENTINEL_PATH.as_posix()] = stage_wp770.sha256_file(
                stage / SENTINEL_PATH
            )
        if output_entries != expected_entries:
            raise AssertionError("WP-1118 changed payloads beyond EBOOT and selected sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        for key in (
            "wp1117_raw_openmw_sha256",
            "wp1117_linked_elf_sha256",
            "wp1117_eboot_sha256",
        ):
            result.pop(key, None)
        result.update(
            {
                "work_package": "WP-1118",
                "purpose": "Retain the distant-building fix while excluding far foliage, rocks, furniture, containers, lights, markers, and actors",
                "source_stage_work_package": "WP-1117",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 388 if refined else 387,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "distant_structure_tier_mode": mode,
                "distant_structure_tier_enabled": refined,
                "distant_structure_activation_radius": 4096 if refined else 2048,
                "distant_structure_retirement_radius": 4608 if refined else 2560,
                "distant_structure_resident_target": 152 if refined else 96,
                "distant_structure_base_radius": 2048,
                "distant_structure_far_structure_only": refined,
                "distant_structure_far_memory_floor_bytes": 12 * 1024 * 1024,
                "distant_structure_near_memory_floor_bytes": 8 * 1024 * 1024,
                "distant_structure_activation_budget": 8,
                "distant_structure_armed_after_chargen_resume": True,
                "same_eboot_pair": True,
                "diagnostic_only": True,
                "production_behavior_changed": False,
                "wp1117_distant_scenery_gap_owner_confirmed": True,
                "wp1117_broad_4096_policy_production_ready": False,
                "bounded_simple_water_preserved": True,
                "stationary_local_settling_preserved": True,
                "wp1118_raw_openmw_sha256": RAW_SHA256,
                "wp1118_linked_elf_sha256": LINKED_SHA256,
                "wp1118_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "only_payload_changes_from_wp1117": [EBOOT_PATH.as_posix()]
                + ([SENTINEL_PATH.as_posix()] if refined else []),
                "distant_structure_gap_closed": False,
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
    parser.add_argument("--mode", choices=("control", "structure-tier"), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or (
        DEFAULT_REFINED_ROOT if args.mode == "structure-tier" else DEFAULT_CONTROL_ROOT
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
        f"WP1118_STAGE_COMPLETE mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
