#!/usr/bin/env python3
"""Stage one of two owned-content WP-1100 terrain-output A/B variants."""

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
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1100-terrain-output-ab-nativepack-v1"
SOURCE_RESULT_SHA256 = "d81109c01b87461fbdc1095e88ab783da2808933684f48d280e5f5683ba662a5"
SOURCE_MANIFEST_SHA256 = "c3955683c480411bb58dee6fffc443519eff00cbedf63b28b19e394c7335b54e"
SOURCE_EBOOT_SHA256 = "4780324a4ac8b56d8ee532e6afb28e32c5c411ada8b2111cad803e5c913dd4bc"
WP1100_EBOOT_SHA256 = "dffc38496dca0a34426fada52bc7f2f15b1471672d938500f1c49a67774ad2ff"
WP1100_LINKED_ELF_SHA256 = "a45eb19f87ddbe63b16bbdef66daa7ad77c8f50dfbd5a207b57b12d5bf1db0f3"
WP1100_RAW_ELF_SHA256 = "c2cce7f7f4903d38a5d090361a0e1b617f85ea0d28c21250976a1bd5fa28b52d"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINELS = {
    "ambient-white": Path("USRDIR/openmw/wp1100-terrain-ambient-white.enabled"),
    "emission-white": Path("USRDIR/openmw/wp1100-terrain-emission-white.enabled"),
}
SENTINEL_DATA = {
    "ambient-white": b"WP-1100 forces terrain global ambient to white.\n",
    "emission-white": b"WP-1100 forces terrain material emission to white.\n",
}


def default_output_root(mode: str) -> Path:
    return ROOT / (
        "artifacts/diagnostics/wp1100-owned-base-morrowind-terrain-"
        f"{mode}-rpcs3-v1"
    )


def build_stage(
    mode: str,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    if mode not in SENTINELS:
        raise ValueError(f"unsupported WP-1100 mode: {mode}")
    stage_wp1092 = (
        stage_wp1099.stage_wp1098.stage_wp1097.stage_wp1096.stage_wp1095
        .stage_wp1094.stage_wp1092
    )
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1100-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1100_EBOOT_SHA256),
        (linked_elf, WP1100_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1100 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1099"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["per_object_sun_handoff_enabled"]
        and source_result["terrain_base_output_trace_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1100 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1100 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    for sentinel in SENTINELS.values():
        if sentinel.as_posix() in source_entries:
            raise ValueError(f"WP-1100 sentinel already present: {sentinel}")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1100 source file drifted: {relative}")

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
        sentinel_path = SENTINELS[mode]
        sentinel = stage / sentinel_path
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(SENTINEL_DATA[mode])

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1092.stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1092.stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1100_EBOOT_SHA256
        expected_entries[sentinel_path.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1100 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1100",
                "purpose": (
                    "Separate terrain vertex-lighting output from later "
                    "texture, raster, and surface output"
                ),
                "source_stage_work_package": "WP-1099",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 388,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "terrain_output_ab_mode": mode,
                "terrain_output_ab_enabled": True,
                "terrain_output_ab_release_default": False,
                "terrain_output_ab_same_executable": True,
                "terrain_output_ab_sentinel": sentinel_path.as_posix(),
                "wp1100_raw_openmw_sha256": WP1100_RAW_ELF_SHA256,
                "wp1100_linked_elf_sha256": WP1100_LINKED_ELF_SHA256,
                "wp1100_eboot_sha256": WP1100_EBOOT_SHA256,
                "eboot_replaced_from_wp1099": True,
                "only_payload_changes_from_wp1099": [
                    EBOOT_PATH.as_posix(),
                    sentinel_path.as_posix(),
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
    parser.add_argument("--mode", choices=sorted(SENTINELS), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or default_output_root(args.mode)
    result = build_stage(
        args.mode,
        output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(
        "WP1100_STAGE_COMPLETE "
        f"mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
