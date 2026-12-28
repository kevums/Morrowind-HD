#!/usr/bin/env python3
"""Stage the accepted WP1103 exterior with late sky/cloud tracing only."""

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
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1104-owned-base-morrowind-late-sky-census-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "0bb1b3b8f79c86c6d65195d10ca89de4a97fe38bccee46abc48fb2a50b313837"
SOURCE_MANIFEST_SHA256 = "4b2004ddc89f44c2de06aa93a85d8b64649d3a62db7db219e8e8f6467bf0cd7f"
SOURCE_EBOOT_SHA256 = "31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
TRACE_SENTINELS = {
    Path("USRDIR/openmw/wp979-environment-transform-census.enabled"):
        b"WP-1104 traces late environment transforms without changing routing.\n",
    Path("USRDIR/openmw/wp996-sky-lifecycle.enabled"):
        b"WP-1104 traces the ordinary sky lifecycle at the panorama camera.\n",
    Path("USRDIR/openmw/wp997-render-bin-invocations.enabled"):
        b"WP-1104 traces late native render-bin callback invocations.\n",
    Path("USRDIR/openmw/wp998-sky-rejections.enabled"):
        b"WP-1104 records any late sky bridge rejection reasons.\n",
    Path("USRDIR/openmw/wp999-sky-leaf-contract.enabled"):
        b"WP-1104 records exact late sky leaf contracts.\n",
    Path("USRDIR/openmw/wp1000-sky-native.enabled"):
        b"WP-1104 records successful late native sky submissions.\n",
    Path("USRDIR/openmw/wp1003-cloud-contract.enabled"):
        b"WP-1104 records cloud texture, UV, alpha, and clip contracts.\n",
    Path("USRDIR/openmw/wp1004-cloud-raster-candidates.enabled"):
        b"WP-1104 records cloud cull and raster candidates.\n",
    Path("USRDIR/openmw/wp1005-cloud-front-face-trace.enabled"):
        b"WP-1104 traces cloud front winding without compensation.\n",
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
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1104 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1103"
        and source_result["base_morrowind_only"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["terrain_branch_free_lighting_release_default"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1104 source-stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 387:
        raise ValueError("WP-1104 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for sentinel in TRACE_SENTINELS:
        if sentinel.as_posix() in source_entries:
            raise ValueError(f"WP-1104 trace sentinel already present: {sentinel}")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1104 source file drifted: {relative}")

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
        for relative, payload in TRACE_SENTINELS.items():
            sentinel = stage / relative
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(payload)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        for relative in TRACE_SENTINELS:
            expected_entries[relative.as_posix()] = sha256_file(stage / relative)
        if output_entries != expected_entries:
            raise AssertionError("WP-1104 changed payloads beyond trace sentinels")
        stage_wp1092.stage_wp805.create_directory_link(
            data_root, stage / stage_wp1092.stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1104",
                "purpose": (
                    "Classify late sky and cloud submission at the accepted "
                    "WP1103 Seyda Neen panorama without changing rendering"
                ),
                "source_stage_work_package": "WP-1103",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 396,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "late_sky_census_enabled": True,
                "late_sky_census_trace_only": True,
                "sky_routing_changed": False,
                "sky_shader_changed": False,
                "sky_depth_blend_cull_changed": False,
                "cloud_front_face_compensation_enabled": False,
                "environment_route_census_enabled": False,
                "environment_route_sky_sentinel_present": False,
                "environment_route_terrain_sentinel_present": False,
                "enabled_trace_sentinels": sorted(
                    relative.name for relative in TRACE_SENTINELS
                ),
                "eboot_reused_from_wp1103": True,
                "wp1104_eboot_sha256": SOURCE_EBOOT_SHA256,
                "only_payload_changes_from_wp1103": sorted(
                    relative.as_posix() for relative in TRACE_SENTINELS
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
        "WP1104_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
