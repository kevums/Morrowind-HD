#!/usr/bin/env python3
"""Stage the terrain panorama with the reviewed UBO sun-light bridge enabled."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_terrain_output_trace_wp1095 as stage_wp1095
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1095-owned-base-morrowind-terrain-output-trace-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1096-ubo-light-bridge-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1096-owned-base-morrowind-ubo-lighting-panorama-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "1117344d569b07436727b5cb99132dc69522ebb76d9d49d21a3334356b019724"
SOURCE_MANIFEST_SHA256 = "0203ad0fa1c7683d032233932ff9fe8a19aed4807eef49afcf36696d3e6c8544"
SOURCE_EBOOT_SHA256 = "33df39672f31c652f323a97bd95804994b00da49303aa2a1f25f53e9e09e9022"
WP1096_EBOOT_SHA256 = "b9a6abe6e24e1b7b52c3503da4232db79d80297cc5939048cc44b16cefec97d6"
WP1096_LINKED_ELF_SHA256 = "5837b51ed296cdcc120fac9975113ee5b25fc927907ebc01972cc2f5ba13729b"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
UBO_LIGHT_SENTINEL = Path("USRDIR/openmw/wp1096-ubo-light-bridge.enabled")
UBO_LIGHT_SENTINEL_DATA = (
    b"WP-1096 decodes OpenMW SingleUBO sun and point lights into the native draw ABI.\n"
)


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    stage_wp1092 = stage_wp1095.stage_wp1094.stage_wp1092
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1096-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1096_EBOOT_SHA256),
        (linked_elf, WP1096_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1096 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1095"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["seyda_neen_panorama_enabled"]
        and source_result["terrain_base_opaque_enabled"]
        and source_result["terrain_base_output_trace_enabled"]
        and not source_result["terrain_blend_first_layer_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1096 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 383:
        raise ValueError("WP-1096 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    if UBO_LIGHT_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1096 UBO-light sentinel already present")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1096 source file drifted: {relative}")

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
        sentinel = stage / UBO_LIGHT_SENTINEL
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(UBO_LIGHT_SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1092.stage_wp1055.stage_wp770.write_payload_manifest(
            stage, output_manifest
        )
        output_entries = stage_wp1092.stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1096_EBOOT_SHA256
        expected_entries[UBO_LIGHT_SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1096 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1096",
                "purpose": (
                    "A/B the native bridge's exact OpenMW SingleUBO sun and "
                    "point-light decoding against the black base-terrain panorama"
                ),
                "source_stage_work_package": "WP-1095",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 384,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "ubo_light_bridge_enabled": True,
                "ubo_light_binding": 0,
                "ubo_light_layout": "LightData packed-colors-position-attenuation 3xvec4",
                "ubo_light_sun_index": 0,
                "ubo_light_point_indices_from_uniform": "PointLightIndex",
                "ubo_light_release_default": False,
                "wp1096_raw_openmw_sha256": (
                    "379347ed9c93257a3282a44f263f0c203e0d2c43c70562a8d1200f66a987952a"
                ),
                "wp1096_linked_elf_sha256": WP1096_LINKED_ELF_SHA256,
                "wp1096_eboot_sha256": WP1096_EBOOT_SHA256,
                "eboot_replaced_from_wp1095": True,
                "only_payload_changes_from_wp1095": [
                    EBOOT_PATH.as_posix(),
                    UBO_LIGHT_SENTINEL.as_posix(),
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
        "WP1096_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
