#!/usr/bin/env python3
"""Stage a same-EBOOT WP1115 control/probe pair for water coverage."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1114-owned-base-morrowind-stationary-local-settling-rpcs3-v2"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1115-water-coverage-nativepack-v1"
DEFAULT_CONTROL_ROOT = ROOT / "artifacts/diagnostics/wp1115-owned-base-morrowind-water-coverage-control-rpcs3-v1"
DEFAULT_PROBE_ROOT = ROOT / "artifacts/diagnostics/wp1115-owned-base-morrowind-water-coverage-probe-rpcs3-v1"
SOURCE_RESULT_SHA256 = "3889dee9d7534d58ac2b180dca524f9758e733b61574174ef979d75b01f26a87"
SOURCE_MANIFEST_SHA256 = "0bce131a60e507aa299efb08f546a603e4cf1035188169695ab47ba4cdebba7c"
SOURCE_EBOOT_SHA256 = "e571e40a21196b51b7064bba59cc399c889ec457fdaeb87b03ccc48097747874"
RAW_SHA256 = "7a3e085dbe75257ce31a27e0577a2632012af69e02d13fc4bb8f9bede17930bb"
LINKED_SHA256 = "41b75f7ad3c6a1576a3882f4e7e2d79af2b5d23402ef111eb37db0e2a6aff475"
EBOOT_SHA256 = "6cc630fa7feb698907b618e5d9afbc146a76d23a387f47bfc87a8262fa51a088"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL_PATH = Path("USRDIR/openmw/wp1115-water-coverage.enabled")
SENTINEL_PAYLOAD = b"WP-1115 marks simple-water raster coverage with constant magenta.\n"


def manifest_dict(path: Path) -> dict[str, str]:
    return {relative.as_posix(): digest for digest, relative in stage_wp770.parse_manifest(path)}


def build_stage(output_root: Path, data_root: Path, profile_path: Path,
                reference_audit_path: Path, force: bool, mode: str) -> dict[str, object]:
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
            raise ValueError(f"WP-1115 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1114"
        and source_result.get("registered_content") == ["Morrowind.esm"]
        and source_result.get("stationary_local_settling_release_default") is True
        and source_result.get("bounded_simple_water_preserved") is True
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1115 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1115 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if SENTINEL_PATH.as_posix() in source_entries:
        raise ValueError("WP-1115 sentinel unexpectedly present in source")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or stage_wp770.sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1115 source file drifted: {relative}")

    owned = stage_wp805.verify_owned_content(
        data_root.resolve(strict=True), profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True))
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
        if mode == "probe":
            sentinel = stage / SENTINEL_PATH
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(SENTINEL_PAYLOAD)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if mode == "probe":
            expected_entries[SENTINEL_PATH.as_posix()] = stage_wp770.sha256_file(
                stage / SENTINEL_PATH)
        if output_entries != expected_entries:
            raise AssertionError("WP-1115 changed payloads beyond EBOOT and selected sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        for key in ("wp1114_raw_openmw_sha256", "wp1114_linked_elf_sha256", "wp1114_eboot_sha256"):
            result.pop(key, None)
        result.update({
            "work_package": "WP-1115",
            "purpose": "Distinguish simple-water raster coverage from clear/fog and sky pixels at the populated Seyda Neen panorama",
            "source_stage_work_package": "WP-1114",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "stage_files": 388 if mode == "probe" else 387,
            "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
            "water_coverage_mode": mode,
            "water_coverage_probe_enabled": mode == "probe",
            "water_coverage_fragment": "constant_magenta" if mode == "probe" else "production_world_lit",
            "water_coverage_source_blend": "alpha",
            "water_coverage_depth_test_preserved": True,
            "water_coverage_depth_write_preserved": False,
            "same_eboot_pair": True,
            "diagnostic_only": True,
            "production_behavior_changed": False,
            "bounded_simple_water_preserved": True,
            "stationary_local_settling_preserved": True,
            "wp1115_raw_openmw_sha256": RAW_SHA256,
            "wp1115_linked_elf_sha256": LINKED_SHA256,
            "wp1115_eboot_sha256": EBOOT_SHA256,
            "raw_openmw_sha256": RAW_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "only_payload_changes_from_wp1114": [EBOOT_PATH.as_posix()]
                + ([SENTINEL_PATH.as_posix()] if mode == "probe" else []),
            "correct_water_rendering_claimed": False,
            "correct_broad_world_rendering_claimed": False,
            "full_exterior_streaming_claimed": False,
            "physical_hardware_target": False,
            "physical_ps3_evidence": False,
            "rpcs3_only": True,
            "owned_content": owned,
        })
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        building.rename(output_root)
        return result
    except Exception:
        if building.exists():
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("control", "probe"), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or (
        DEFAULT_PROBE_ROOT if args.mode == "probe" else DEFAULT_CONTROL_ROOT)
    result = build_stage(output_root, args.data_root, args.profile,
                         args.reference_audit, args.force, args.mode)
    print(
        f"WP1115_STAGE_COMPLETE mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
