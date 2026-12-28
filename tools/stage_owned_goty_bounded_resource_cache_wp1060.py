#!/usr/bin/env python3
"""Stage the WP1060 bounded native-resource-cache diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1059-owned-goty-canonical-race-selection-rpcs3-v3"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1060-owned-goty-bounded-resource-cache-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1060-bounded-resource-cache-nativepack-v1"
)
SOURCE_RESULT_SHA256 = (
    "884f8e1b9bf1a6f6ebb9d3f743b35176f8efbfb23b06b822b83b0a26b1076b4c"
)
SOURCE_MANIFEST_SHA256 = (
    "11d45a3c0c0cd62a871ab9061233e608c5ff74fa5832048b476ba341e0c16c87"
)
SOURCE_EBOOT_SHA256 = (
    "1c499adc41195efbdbb32ff62f8677a587191e01c963cb9e96855cd081b16260"
)
RAW_OPENMW_SHA256 = (
    "2065cef2d26862a6097bf5da8b6ed26e0c2a24ce80871f0b63de5014f5baae3c"
)
LINKED_ELF_SHA256 = (
    "223f4ac1a70ef66b8e608b1a26360ac5953382ce9119415b4f8a3373c8f9facf"
)
EBOOT_SHA256 = (
    "00f1e72b904737dfbd0c7d5ffd962794de4fb63e1064fc2e46ba67d18f174c17"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL = Path("USRDIR/openmw/wp1060-bounded-resource-cache.enabled")
SENTINEL_DATA = b"wp1060-bounded-resource-cache-v1\n"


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
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1060-linked.elf").resolve(
        strict=True
    )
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
            raise ValueError(f"WP-1060 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1059"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["diagnostic_race_selection_enabled"]
        and source_result["canonical_first_time_race_returns_to_world"]
        and source_result["chargen_collision_skeleton_preserved"]
        and source_result["low_memory_cloud_suppression_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1060 source stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 375:
        raise ValueError("WP-1060 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1060 source already contains the cache sentinel")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1060 source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1060 source file drifted: {relative}")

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
                "WP-1060 differs from WP1059 beyond EBOOT and one sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1060",
                "purpose": (
                    "bound native geometry and texture cache lookup work to "
                    "the populated prefixes during canonical single-player"
                ),
                "source_work_package": "WP-1059",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "source_files": 375,
                "stage_files": 376,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "linked_imports": 640,
                "bounded_resource_cache_lookup_enabled": True,
                "geometry_cache_capacity": 4096,
                "texture_cache_capacity": 2048,
                "geometry_lookup_bounded_to_populated_prefix": True,
                "texture_lookup_bounded_to_populated_prefix": True,
                "resource_cache_capacity_reduced": False,
                "world_geometry_suppressed_by_optimization": False,
                "world_textures_suppressed_by_optimization": False,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "owner_content_linked_not_copied": True,
                "payload_manifest_excludes_game_content": True,
                "only_payload_changes_from_wp1059": [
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
