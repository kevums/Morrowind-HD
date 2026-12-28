#!/usr/bin/env python3
"""Stage a panorama-armed same-submit atmosphere front-face A/B."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_terrain_branch_free_lighting_wp1103 as stage_wp1103
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1103-owned-base-morrowind-terrain-branch-free-lighting-rpcs3-v2"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1106-atmosphere-front-face-ab-nativepack-v2"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1106-owned-base-morrowind-atmosphere-front-face-ab-rpcs3-v2"
)
SOURCE_RESULT_SHA256 = "0bb1b3b8f79c86c6d65195d10ca89de4a97fe38bccee46abc48fb2a50b313837"
SOURCE_MANIFEST_SHA256 = "4b2004ddc89f44c2de06aa93a85d8b64649d3a62db7db219e8e8f6467bf0cd7f"
SOURCE_EBOOT_SHA256 = "31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1"
WP1106_RAW_ELF_SHA256 = "89d8b4a9372ca642506a28822e259b70e46bd15ef03751eb5f2f0c922358a77b"
WP1106_LINKED_ELF_SHA256 = "dd96ae76dbe355a5c2beb04e4bb903cfdaafba039afde6621ad8c079d0e73b28"
WP1106_EBOOT_SHA256 = "e82ee4a6f5fcfec8d43f2173ed1ac7af40ced5fe0c6478b810e8b83463a2a415"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
TRACE_SENTINELS = {
    Path("USRDIR/openmw/wp1106-atmosphere-front-face-ab.enabled"):
        b"WP-1106 compares ordinary atmosphere pass 0 with a same-packet clockwise-front draw.\n",
}


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    stage_wp1099 = stage_wp1103.stage_wp1099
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
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1106-linked.elf").resolve(strict=True)
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (replacement_eboot, WP1106_EBOOT_SHA256),
        (linked_elf, WP1106_LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1106 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1103"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["terrain_branch_free_lighting_release_default"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1106 source-stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1106 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for sentinel in TRACE_SENTINELS:
        if sentinel.as_posix() in source_entries:
            raise ValueError(f"WP-1106 sentinel already present: {sentinel}")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1106 source file drifted: {relative}")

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
        for relative, payload in TRACE_SENTINELS.items():
            sentinel = stage / relative
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(payload)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = WP1106_EBOOT_SHA256
        for relative in TRACE_SENTINELS:
            expected_entries[relative.as_posix()] = sha256_file(stage / relative)
        if output_entries != expected_entries:
            raise AssertionError("WP-1106 changed payloads beyond EBOOT and one sentinel")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1106",
                "purpose": (
                    "Compare ordinary atmosphere pass 0 with a same-submit "
                    "clockwise-front diagnostic draw at the Seyda Neen panorama"
                ),
                "source_stage_work_package": "WP-1103",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 388,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "atmosphere_front_face_ab_enabled": True,
                "panorama_camera_armed": True,
                "ordinary_control_draw": True,
                "same_packet_variant_draw": True,
                "variant_front_winding_only": True,
                "late_depth_reassert_before_each_draw": True,
                "source_front_winding": "counter_clockwise",
                "variant_front_winding": "clockwise",
                "source_state_restored": True,
                "cloud_pass_affected": False,
                "sky_routing_changed": False,
                "sky_shader_changed": False,
                "sky_depth_blend_changed": False,
                "production_repair_enabled": False,
                "wp1106_raw_openmw_sha256": WP1106_RAW_ELF_SHA256,
                "wp1106_linked_elf_sha256": WP1106_LINKED_ELF_SHA256,
                "wp1106_eboot_sha256": WP1106_EBOOT_SHA256,
                "eboot_replaced_from_wp1103": True,
                "only_payload_changes_from_wp1103": sorted(
                    [EBOOT_PATH.as_posix()]
                    + [relative.as_posix() for relative in TRACE_SENTINELS]
                ),
                "correct_sky_rendering_claimed": False,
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
        "WP1106_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
