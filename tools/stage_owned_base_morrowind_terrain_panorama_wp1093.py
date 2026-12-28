#!/usr/bin/env python3
"""Stage WP1092 with the reviewed native terrain base/blend contracts enabled."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_seyda_neen_panorama_wp1092 as stage_wp1092
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1092-owned-base-morrowind-seyda-neen-panorama-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1093-owned-base-morrowind-terrain-panorama-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "93681a35c4a0fe49fbe1f07ad9b818e2f61409f0defa1ccce2cd75e22935c19d"
SOURCE_MANIFEST_SHA256 = "86443d95506f754ac865b74fd43e58a2547d4607d4a579161088d4fa8633d18d"
EBOOT_SHA256 = "c6a609b513db77b31400064a8c43c96defda8a97266240280f81207adb13bdf8"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
TERRAIN_SENTINELS = {
    Path("USRDIR/openmw/wp968-terrain-base-opaque.enabled"):
        b"WP-1093 retains reviewed WP-968 opaque terrain-base routing.\n",
    Path("USRDIR/openmw/wp970-terrain-blend-native.enabled"):
        b"WP-1093 retains reviewed WP-970 first terrain-blend routing.\n",
    Path("USRDIR/openmw/wp975-terrain-blend-write-normals.enabled"):
        b"WP-1093 observes the baked WP-975 writeNormals alias.\n",
    Path("USRDIR/openmw/wp976-terrain-blend-second-layer.enabled"):
        b"WP-1093 retains reviewed WP-976 second terrain-blend routing.\n",
    Path("USRDIR/openmw/wp978-terrain-blend-third-layer.enabled"):
        b"WP-1093 retains reviewed WP-978 third terrain-blend routing.\n",
}


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)

    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, EBOOT_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1093 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1092"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["registered_archives"] == ["Morrowind.bsa"]
        and source_result["populated_exterior_enabled"]
        and source_result["seyda_neen_panorama_enabled"]
        and source_result["seyda_neen_panorama_resident_target"] == 92
        and not source_result["wide_seyda_neen_readback_enabled"]
        and not source_result["final_expansion_support_claimed"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1093 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 381:
        raise ValueError("WP-1093 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1093 source file drifted: {relative}")
    for sentinel in TERRAIN_SENTINELS:
        if sentinel.as_posix() in source_entries:
            raise ValueError(f"WP-1093 terrain sentinel already present: {sentinel}")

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
        for relative, data in TERRAIN_SENTINELS.items():
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1092.stage_wp1055.stage_wp770.write_payload_manifest(
            stage, output_manifest
        )
        output_entries = stage_wp1092.stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        for relative in TERRAIN_SENTINELS:
            expected_entries[relative.as_posix()] = sha256_file(stage / relative)
        if output_entries != expected_entries:
            raise AssertionError("WP-1093 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1093",
                "purpose": (
                    "restore the previously reviewed terrain base and encountered "
                    "blend layers to the farther-back Seyda Neen panorama"
                ),
                "source_stage_work_package": "WP-1092",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 386,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "terrain_base_opaque_enabled": True,
                "terrain_blend_first_layer_enabled": True,
                "terrain_blend_write_normals_evidence_enabled": True,
                "terrain_blend_second_layer_enabled": True,
                "terrain_blend_third_layer_enabled": True,
                "terrain_blend_fourth_layer_enabled": False,
                "terrain_contracts_previously_reviewed": True,
                "eboot_unchanged_from_wp1092": True,
                "only_payload_changes_from_wp1092": [
                    path.as_posix() for path in TERRAIN_SENTINELS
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
        "WP1093_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
