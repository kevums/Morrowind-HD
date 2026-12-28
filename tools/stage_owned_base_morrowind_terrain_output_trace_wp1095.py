#!/usr/bin/env python3
"""Stage the WP1094 base-terrain panorama with exact output-state tracing."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_base_terrain_panorama_wp1094 as stage_wp1094
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1094-owned-base-morrowind-base-terrain-panorama-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1095-terrain-base-output-trace-nativepack-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1095-owned-base-morrowind-terrain-output-trace-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "8ede495ca534089dd02c46a4f75be98ee3f4214eab146de6c6bdb236f4fa8adc"
SOURCE_MANIFEST_SHA256 = "9dd2f9e29ac46cf333d47418c869b3c96c31f4dcd14eb0c57f9e0ebe65869567"
SOURCE_EBOOT_SHA256 = "c6a609b513db77b31400064a8c43c96defda8a97266240280f81207adb13bdf8"
WP1095_EBOOT_SHA256 = "33df39672f31c652f323a97bd95804994b00da49303aa2a1f25f53e9e09e9022"
WP1095_LINKED_ELF_SHA256 = "dcef5613a0b2db911e145d57287e251150ae94d693ed272bba05637945dc3bb9"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
TRACE_SENTINEL = Path("USRDIR/openmw/wp1095-terrain-base-output-trace.enabled")
TRACE_SENTINEL_DATA = (
    b"WP-1095 traces exact terrain-base geometry, texture, lighting, material, and fog inputs.\n"
)


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    stage_wp1092 = stage_wp1094.stage_wp1092
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1095-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1095_EBOOT_SHA256),
        (linked_elf, WP1095_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1095 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1094"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["seyda_neen_panorama_enabled"]
        and source_result["terrain_base_opaque_enabled"]
        and not source_result["terrain_blend_first_layer_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1095 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 382:
        raise ValueError("WP-1095 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    if TRACE_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1095 trace sentinel already present")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1095 source file drifted: {relative}")

    owned = stage_wp1092.stage_wp805.verify_owned_content(
        data_root.resolve(strict=True),
        profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True),
    )
    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (building, output_root if force else None):
        if candidate is not None and candidate.exists():
            stage_wp1092.stage_wp805._remove_output_tree(candidate)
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
        shutil.copy2(replacement_eboot, stage / EBOOT_PATH)
        sentinel = stage / TRACE_SENTINEL
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(TRACE_SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1092.stage_wp1055.stage_wp770.write_payload_manifest(
            stage, output_manifest
        )
        output_entries = stage_wp1092.stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1095_EBOOT_SHA256
        expected_entries[TRACE_SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1095 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1095",
                "purpose": (
                    "capture exact geometry, texture, vertex-color, lighting, "
                    "material, and fog inputs for every unique opaque terrain-base draw"
                ),
                "source_stage_work_package": "WP-1094",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 383,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "terrain_base_output_trace_enabled": True,
                "terrain_base_output_trace_maximum_unique_draws": 32,
                "wp1095_raw_openmw_sha256": (
                    "ab3ef6d841ad622b38972280a89f1b6f875bff5cfe3acbf465f486ab1ab94dd3"
                ),
                "wp1095_linked_elf_sha256": WP1095_LINKED_ELF_SHA256,
                "wp1095_eboot_sha256": WP1095_EBOOT_SHA256,
                "eboot_replaced_from_wp1094": True,
                "only_payload_changes_from_wp1094": [
                    EBOOT_PATH.as_posix(),
                    TRACE_SENTINEL.as_posix(),
                ],
                "correct_exterior_rendering_claimed": False,
                "broad_world_visible_claimed": False,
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
            stage_wp1092.stage_wp805._remove_output_tree(building)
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
        "WP1095_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
