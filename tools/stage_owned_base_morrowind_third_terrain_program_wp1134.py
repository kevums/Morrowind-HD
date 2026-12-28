#!/usr/bin/env python3
"""Stage same-EBOOT WP1134 third terrain-layer program-class A/B probes."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1133-owned-base-morrowind-second-terrain-blend-census-rpcs3-v1"
EBOOT_SOURCE = ROOT / "artifacts/diagnostics/wp1134-third-terrain-program-selector-nativepack-v1/EBOOT.BIN"
SOURCE_RESULT_SHA256 = "80a29ebb6da4b15cc7c60246c3a3d11e99a14f571f5445e37b3117d02dfec006"
SOURCE_MANIFEST_SHA256 = "faf393bb7a3afe0920f5e18dfe77cb9ed062dcb172135430e4bf34a6447a5d91"
SOURCE_EBOOT_SHA256 = "33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d"
EBOOT_SHA256 = "2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
PROGRAMS = {
    "exact": {
        "work_package": "WP-1134",
        "output": "wp1134-owned-base-morrowind-third-exact-rpcs3-v1",
        "sentinel": Path("USRDIR/openmw/wp1134-terrain-blend-third-exact.enabled"),
        "contents": b"WP-1134 admits only the exact third-layer terrain program.\n",
    },
    "write-normals": {
        "work_package": "WP-1135",
        "output": "wp1135-owned-base-morrowind-third-write-normals-rpcs3-v1",
        "sentinel": Path("USRDIR/openmw/wp1134-terrain-blend-third-write-normals.enabled"),
        "contents": b"WP-1135 admits only the write-normals third-layer terrain alias.\n",
    },
}


def manifest_dict(path: Path) -> dict[str, str]:
    return {relative.as_posix(): digest for digest, relative in stage_wp770.parse_manifest(path)}


def build_stage(
    program_class: str,
    output_root: Path | None,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    config = PROGRAMS[program_class]
    output_root = output_root or ROOT / "artifacts/diagnostics" / str(config["output"])
    output_root = stage_wp770.validate_output_root(output_root)
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    sentinel = config["sentinel"]
    assert isinstance(sentinel, Path)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (EBOOT_SOURCE, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1134 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1133"
        and source_result.get("terrain_blend_first_layer_enabled") is True
        and source_result.get("terrain_blend_second_layer_enabled") is True
        and source_result.get("terrain_blend_third_layer_enabled") is False
        and source_result.get("terrain_blend_deep_census_enabled") is True
        and source_result.get("candidate_viewing_distance") == 4096
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1134 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    source_entries = manifest_dict(source_manifest)
    if len(entries) != 394 or sentinel.as_posix() in source_entries:
        raise ValueError("WP-1134 source manifest shape drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or stage_wp770.sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1134 source file drifted: {relative}")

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
            source = EBOOT_SOURCE if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        destination = stage / sentinel
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(config["contents"])

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[sentinel.as_posix()] = stage_wp770.sha256_file(destination)
        if manifest_dict(output_manifest) != expected_entries:
            raise AssertionError("WP-1134 changed payloads beyond EBOOT and selected sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        work_package = str(config["work_package"])
        result = dict(source_result)
        result.update(
            {
                "work_package": work_package,
                "purpose": f"Identify third terrain-layer artifact ownership for {program_class} program class",
                "source_stage_work_package": "WP-1133",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 395,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "eboot_sha256": EBOOT_SHA256,
                "wp1134_same_eboot_comparison": True,
                "wp1134_third_layer_program_class": program_class,
                "terrain_blend_third_layer_enabled": True,
                "terrain_blend_third_layer_complete": False,
                "terrain_blend_fourth_layer_enabled": False,
                "only_payload_changes_from_wp1133": [EBOOT_PATH.as_posix(), sentinel.as_posix()],
                "diagnostic_only": True,
                "release_behavior_promoted": False,
                "broad_world_complete": False,
                "single_player_start_to_visible_world_gate_complete": False,
                "tes3mp_start_to_visible_world_gate_complete": False,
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
    parser.add_argument("--program-class", choices=sorted(PROGRAMS), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.program_class, args.output_root, args.data_root,
        args.profile, args.reference_audit, args.force,
    )
    print(
        f"WP1134_STAGE_COMPLETE output_class={args.program_class} "
        f"work_package={result['work_package']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
