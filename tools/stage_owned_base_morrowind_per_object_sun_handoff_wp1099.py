#!/usr/bin/env python3
"""Stage the owned single-player panorama with the live OpenMW sun handoff."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_leaf_ubo_lighting_panorama_wp1098 as stage_wp1098
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1098-owned-base-morrowind-leaf-ubo-lighting-panorama-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1099-per-object-sun-handoff-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1099-owned-base-morrowind-per-object-sun-handoff-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "3af646c712f4658f8a441db079e522050165506b3baabd9875afd9766090e154"
SOURCE_MANIFEST_SHA256 = "c2c68c9e5d8171e4f7031c3a538f142dba442e41fb6d60e20a94a1df4aec916f"
SOURCE_EBOOT_SHA256 = "f0dedf81c1b528fbd917e8c4a6344f2632619b8ec6fcb0d0220ddff0e4680e4f"
WP1099_EBOOT_SHA256 = "4780324a4ac8b56d8ee532e6afb28e32c5c411ada8b2111cad803e5c913dd4bc"
WP1099_LINKED_ELF_SHA256 = "88e7ef4a6710699d6e36fc94ba16f4966e2a857e49b286019726fb0b874f3640"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL = Path("USRDIR/openmw/wp1099-per-object-sun-handoff.enabled")
SENTINEL_DATA = (
    b"WP-1099 publishes OpenMW's live compatibility-mode sun into the native draw ABI.\n"
)


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    stage_wp1092 = (
        stage_wp1098.stage_wp1097.stage_wp1096.stage_wp1095.stage_wp1094.stage_wp1092
    )
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1099-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1099_EBOOT_SHA256),
        (linked_elf, WP1099_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1099 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1098"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["leaf_ubo_light_binding_enabled"]
        and source_result["terrain_base_output_trace_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1099 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 386:
        raise ValueError("WP-1099 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    if SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1099 sun-handoff sentinel already present")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1099 source file drifted: {relative}")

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
        expected_entries[EBOOT_PATH.as_posix()] = WP1099_EBOOT_SHA256
        expected_entries[SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1099 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1099",
                "purpose": (
                    "Publish OpenMW's live compatibility-lighting sun matrix "
                    "to native terrain and static draws"
                ),
                "source_stage_work_package": "WP-1098",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 387,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "per_object_sun_handoff_enabled": True,
                "per_object_sun_handoff_release_default": False,
                "per_object_sun_handoff_overwrites_resolved_lights": False,
                "wp1099_raw_openmw_sha256": (
                    "696a1ac2236a0a99befc8b594917aa23856396337ee2bd3449601415e368ac4f"
                ),
                "wp1099_linked_elf_sha256": WP1099_LINKED_ELF_SHA256,
                "wp1099_eboot_sha256": WP1099_EBOOT_SHA256,
                "eboot_replaced_from_wp1098": True,
                "only_payload_changes_from_wp1098": [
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
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        "WP1099_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
