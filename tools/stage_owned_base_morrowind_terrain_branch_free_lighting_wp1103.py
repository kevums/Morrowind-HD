#!/usr/bin/env python3
"""Stage base Morrowind with release-default branch-free terrain lighting."""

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
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1103-terrain-branch-free-lighting-nativepack-v2"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1103-owned-base-morrowind-terrain-branch-free-lighting-rpcs3-v2"
)
SOURCE_RESULT_SHA256 = "d81109c01b87461fbdc1095e88ab783da2808933684f48d280e5f5683ba662a5"
SOURCE_MANIFEST_SHA256 = "c3955683c480411bb58dee6fffc443519eff00cbedf63b28b19e394c7335b54e"
SOURCE_EBOOT_SHA256 = "4780324a4ac8b56d8ee532e6afb28e32c5c411ada8b2111cad803e5c913dd4bc"
WP1103_RAW_ELF_SHA256 = "4a7d7649b185ce1a8831471b20f77cc1e3e8e6af19ce1b8bd215641cfa8d2c57"
WP1103_LINKED_ELF_SHA256 = "2c7b6102f3bd53bbd6bc414ce58569a840f2f51347e33f7b576cfabec2184873"
WP1103_EBOOT_SHA256 = "31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")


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
    stage_wp1055 = stage_wp1092.stage_wp1055
    sha256_file = stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1103-linked.elf").resolve(strict=True)
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1103_EBOOT_SHA256),
        (linked_elf, WP1103_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1103 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1099"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["per_object_sun_handoff_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1103 source-stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1103 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1103 source file drifted: {relative}")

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

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1103_EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError("WP-1103 changed payloads other than EBOOT.BIN")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1103",
                "purpose": (
                    "Replace the PS3-incompatible dynamic terrain-lighting loop "
                    "with literal branch-free primary-light accumulation"
                ),
                "source_stage_work_package": "WP-1099",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 387,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "terrain_branch_free_lighting_enabled": True,
                "terrain_branch_free_lighting_release_default": True,
                "terrain_dynamic_lighting_branch_count": 0,
                "terrain_literal_point_light_slots": 7,
                "terrain_vertex_program": "terrain_base",
                "terrain_fragment_program": "terrain_base",
                "wp1103_runtime_marker": (
                    "OPENMW_PS3_WP1103_TERRAIN_BRANCH_FREE_LIGHTING"
                ),
                "wp1103_raw_openmw_sha256": WP1103_RAW_ELF_SHA256,
                "wp1103_linked_elf_sha256": WP1103_LINKED_ELF_SHA256,
                "wp1103_eboot_sha256": WP1103_EBOOT_SHA256,
                "eboot_replaced_from_wp1099": True,
                "only_payload_changes_from_wp1099": [EBOOT_PATH.as_posix()],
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
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        "WP1103_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
