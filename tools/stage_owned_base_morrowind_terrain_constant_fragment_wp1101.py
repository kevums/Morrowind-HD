#!/usr/bin/env python3
"""Stage owned base Morrowind with constant-magenta terrain fragments."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_per_object_sun_handoff_wp1099 as stage_wp1099
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1099-owned-base-morrowind-per-object-sun-handoff-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1101-terrain-constant-fragment-nativepack-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1101-owned-base-morrowind-terrain-constant-fragment-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "d81109c01b87461fbdc1095e88ab783da2808933684f48d280e5f5683ba662a5"
SOURCE_MANIFEST_SHA256 = "c3955683c480411bb58dee6fffc443519eff00cbedf63b28b19e394c7335b54e"
SOURCE_EBOOT_SHA256 = "4780324a4ac8b56d8ee532e6afb28e32c5c411ada8b2111cad803e5c913dd4bc"
WP1101_RAW_ELF_SHA256 = "7889d9da63630600319e5fda48339d55af9bc03994e09b08b1cbcd02217036d2"
WP1101_LINKED_ELF_SHA256 = "ec4e0d311fe4eca0c36b85277168e78539a642a44f0b1da3bbe5baddb4e0b97f"
WP1101_EBOOT_SHA256 = "507e4df883fc35b0e286980fbc31577a2118661d3f3473fde1e7eb3698cbe4b5"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL = Path("USRDIR/openmw/wp1101-terrain-constant-magenta.enabled")
SENTINEL_DATA = (
    b"WP-1101 binds an input-free constant-magenta fragment program to terrain base draws.\n"
)


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    stage_wp1092 = (
        stage_wp1099.stage_wp1098.stage_wp1097.stage_wp1096.stage_wp1095
        .stage_wp1094.stage_wp1092
    )
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1101-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1101_EBOOT_SHA256),
        (linked_elf, WP1101_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1101 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1099"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["per_object_sun_handoff_enabled"]
        and source_result["terrain_base_output_trace_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1101 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1101 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    if SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1101 sentinel already present")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1101 source file drifted: {relative}")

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
        sentinel = stage / SENTINEL
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1092.stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1092.stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1101_EBOOT_SHA256
        expected_entries[SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1101 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1101",
                "purpose": (
                    "Separate terrain fragment texture output from visible "
                    "coverage, depth, culling, placement, and surface output"
                ),
                "source_stage_work_package": "WP-1099",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 388,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "terrain_constant_fragment_enabled": True,
                "terrain_constant_fragment_program": "diagnostic_constant_magenta",
                "terrain_constant_fragment_inputs": 0,
                "terrain_constant_fragment_constants": 0,
                "terrain_constant_fragment_release_default": False,
                "terrain_depth_state_preserved": True,
                "terrain_cull_state_preserved": True,
                "terrain_vertex_program_preserved": True,
                "wp1101_raw_openmw_sha256": WP1101_RAW_ELF_SHA256,
                "wp1101_linked_elf_sha256": WP1101_LINKED_ELF_SHA256,
                "wp1101_eboot_sha256": WP1101_EBOOT_SHA256,
                "eboot_replaced_from_wp1099": True,
                "only_payload_changes_from_wp1099": [
                    EBOOT_PATH.as_posix(),
                    SENTINEL.as_posix(),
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
        "WP1101_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
