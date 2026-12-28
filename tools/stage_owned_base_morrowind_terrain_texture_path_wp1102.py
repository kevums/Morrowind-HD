#!/usr/bin/env python3
"""Stage one of three owned-content WP-1102 terrain texture-path variants."""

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
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1102-terrain-texture-path-nativepack-v1"
SOURCE_RESULT_SHA256 = "d81109c01b87461fbdc1095e88ab783da2808933684f48d280e5f5683ba662a5"
SOURCE_MANIFEST_SHA256 = "c3955683c480411bb58dee6fffc443519eff00cbedf63b28b19e394c7335b54e"
SOURCE_EBOOT_SHA256 = "4780324a4ac8b56d8ee532e6afb28e32c5c411ada8b2111cad803e5c913dd4bc"
WP1102_RAW_ELF_SHA256 = "c6cc8c793073a31612848f338905f7d06608122d882cf39c5d60c982ee578576"
WP1102_LINKED_ELF_SHA256 = "bc8e8ef9933fe9fa27be071756a1997c3c217c5ee1d4acaa164a5a50991750cf"
WP1102_EBOOT_SHA256 = "cf81649b2179bb8a882fe68c827d71c15c6aea5e321344fabfa35f79e89437d8"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
TRACE_SENTINEL = Path("USRDIR/openmw/wp1102-terrain-texture-path.enabled")
TRACE_SENTINEL_DATA = (
    b"WP-1102 traces decoded terrain pixels before native texture upload.\n"
)
MODE_SENTINELS = {
    "fixed-uv": Path("USRDIR/openmw/wp1102-terrain-fixed-uv.enabled"),
    "interpolated-uv": Path("USRDIR/openmw/wp1102-terrain-interpolated-uv.enabled"),
    "white-texture": Path("USRDIR/openmw/wp1102-terrain-white-texture.enabled"),
}
MODE_SENTINEL_DATA = {
    "fixed-uv": b"WP-1102 samples five fixed coordinates from each terrain texture.\n",
    "interpolated-uv": b"WP-1102 samples terrain textures through TEXCOORD0 without lighting or fog.\n",
    "white-texture": b"WP-1102 feeds the production terrain shader a known opaque white texture.\n",
}
MODE_PROGRAMS = {
    "fixed-uv": "diagnostic_terrain_fixed_uv",
    "interpolated-uv": "diagnostic_terrain_interpolated_uv",
    "white-texture": "terrain_base",
}


def default_output_root(mode: str) -> Path:
    return ROOT / (
        "artifacts/diagnostics/wp1102-owned-base-morrowind-terrain-"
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
    if mode not in MODE_SENTINELS:
        raise ValueError(f"unsupported WP-1102 mode: {mode}")
    stage_wp1092 = (
        stage_wp1099.stage_wp1098.stage_wp1097.stage_wp1096.stage_wp1095
        .stage_wp1094.stage_wp1092
    )
    sha256_file = stage_wp1092.stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    replacement_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1102-linked.elf").resolve(strict=True)
    output_root = stage_wp1092.stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1102_EBOOT_SHA256),
        (linked_elf, WP1102_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1102 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1099"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["per_object_sun_handoff_enabled"]
        and source_result["terrain_base_output_trace_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1102 source-stage contract did not pass")

    entries = stage_wp1092.stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1102 source file count drifted")
    source_entries = stage_wp1092.stage_wp1055.manifest_dict(source_manifest)
    for sentinel in (TRACE_SENTINEL, *MODE_SENTINELS.values()):
        if sentinel.as_posix() in source_entries:
            raise ValueError(f"WP-1102 sentinel already present: {sentinel}")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1102 source file drifted: {relative}")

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
        trace_sentinel = stage / TRACE_SENTINEL
        trace_sentinel.parent.mkdir(parents=True, exist_ok=True)
        trace_sentinel.write_bytes(TRACE_SENTINEL_DATA)
        mode_sentinel_path = MODE_SENTINELS[mode]
        mode_sentinel = stage / mode_sentinel_path
        mode_sentinel.write_bytes(MODE_SENTINEL_DATA[mode])

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1092.stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1092.stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1102_EBOOT_SHA256
        expected_entries[TRACE_SENTINEL.as_posix()] = sha256_file(trace_sentinel)
        expected_entries[mode_sentinel_path.as_posix()] = sha256_file(mode_sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1102 changed unexpected payloads")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1102",
                "purpose": (
                    "Separate decoded terrain pixels, RSX texture fetch, UV interpolation, "
                    "and production terrain fragment composition"
                ),
                "source_stage_work_package": "WP-1099",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 389,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "terrain_texture_path_mode": mode,
                "terrain_texture_path_program": MODE_PROGRAMS[mode],
                "terrain_decoded_pixel_trace_enabled": True,
                "terrain_decoded_pixel_trace_path": (
                    "/dev_hdd0/tmp/openmw_ps3_wp1102_terrain_texture_path.txt"
                ),
                "terrain_fixed_uv_sample_count": 5 if mode == "fixed-uv" else 0,
                "terrain_interpolated_uv_enabled": mode == "interpolated-uv",
                "terrain_white_texture_replacement_enabled": mode == "white-texture",
                "terrain_texture_path_release_default": False,
                "terrain_depth_state_preserved": True,
                "terrain_cull_state_preserved": True,
                "terrain_vertex_program_preserved": True,
                "wp1102_raw_openmw_sha256": WP1102_RAW_ELF_SHA256,
                "wp1102_linked_elf_sha256": WP1102_LINKED_ELF_SHA256,
                "wp1102_eboot_sha256": WP1102_EBOOT_SHA256,
                "eboot_replaced_from_wp1099": True,
                "only_payload_changes_from_wp1099": [
                    EBOOT_PATH.as_posix(),
                    TRACE_SENTINEL.as_posix(),
                    mode_sentinel_path.as_posix(),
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
    parser.add_argument("--mode", choices=sorted(MODE_SENTINELS), required=True)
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
        "WP1102_STAGE_COMPLETE "
        f"mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
