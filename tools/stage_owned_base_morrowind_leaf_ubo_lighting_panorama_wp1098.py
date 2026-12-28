#!/usr/bin/env python3
"""Stage the terrain panorama with OpenMW's light UBO bound per render leaf."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_state_stack_ubo_lighting_panorama_wp1097 as stage_wp1097
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1097-owned-base-morrowind-state-stack-ubo-lighting-panorama-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1098-leaf-ubo-light-binding-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1098-owned-base-morrowind-leaf-ubo-lighting-panorama-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "cb6974ba7d8955d46fb7f2d96c45ad3b842317c1cc660a7727e4f63a5f2e4c66"
SOURCE_MANIFEST_SHA256 = "d34365590331a1ec205e8f64aae48d33f5bb2e2d28fd528887eacae2fdd92668"
SOURCE_EBOOT_SHA256 = "8dc1160bc1801b3b1d425582892e82d73183af40682d697a3d2f2d1139fffe21"
WP1098_EBOOT_SHA256 = "f0dedf81c1b528fbd917e8c4a6344f2632619b8ec6fcb0d0220ddff0e4680e4f"
WP1098_LINKED_ELF_SHA256 = "1fbcbb677fa5afa19704e39262a077ffe0fd5213253d68707ff552bc8e9bee46"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL = Path("USRDIR/openmw/wp1098-leaf-ubo-light-binding.enabled")
SENTINEL_DATA = (
    b"WP-1098 binds and refreshes OpenMW's current light UBO on each cached leaf StateSet.\n"
)


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    stage_wp1092 = (
        stage_wp1097.stage_wp1096.stage_wp1095.stage_wp1094.stage_wp1092
    )
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1098-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1098_EBOOT_SHA256),
        (linked_elf, WP1098_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1098 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1097"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["ubo_light_state_stack_fallback_enabled"]
        and source_result["terrain_base_output_trace_enabled"]
        and not source_result["terrain_blend_first_layer_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1098 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 385:
        raise ValueError("WP-1098 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    if SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1098 leaf-UBO sentinel already present")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1098 source file drifted: {relative}")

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
        expected_entries[EBOOT_PATH.as_posix()] = WP1098_EBOOT_SHA256
        expected_entries[SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1098 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1098",
                "purpose": (
                    "Expose and refresh OpenMW's current double-buffered light UBO "
                    "on each cached render-leaf StateSet"
                ),
                "source_stage_work_package": "WP-1097",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 386,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "leaf_ubo_light_binding_enabled": True,
                "leaf_ubo_light_binding_refreshed_per_frame": True,
                "leaf_ubo_light_binding_index": 0,
                "leaf_ubo_light_binding_release_default": False,
                "wp1098_raw_openmw_sha256": (
                    "a23e08f08c64460b6a05ee11910bb07fefbe07778af96768ae66ac3756dbf8f1"
                ),
                "wp1098_linked_elf_sha256": WP1098_LINKED_ELF_SHA256,
                "wp1098_eboot_sha256": WP1098_EBOOT_SHA256,
                "eboot_replaced_from_wp1097": True,
                "only_payload_changes_from_wp1097": [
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
        "WP1098_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
