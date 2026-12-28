#!/usr/bin/env python3
"""Stage the WP1086 image with only base Morrowind registered for RPCS3."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_compact_linear_keyframes_wp1086 as stage_wp1086
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1086-owned-goty-compact-linear-keyframes-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1088-owned-base-morrowind-office-headroom-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "8f9c5052e52d45ef3958e393a8a7ea5bb4f35afd59c320e55a5146f43fcdffec"
SOURCE_MANIFEST_SHA256 = "2b32c979f0244345b7d27f620a66650974ecf7a820ab252e01bc9595ab7de2dc"
EBOOT_SHA256 = stage_wp1086.EBOOT_SHA256
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")
REMOVED_CONFIG_LINES = {
    "fallback-archive=Tribunal.bsa",
    "fallback-archive=Bloodmoon.bsa",
    "content=Tribunal.esm",
    "content=Bloodmoon.esm",
    "tes3mp-data-file=Tribunal.esm|F481F334",
    "tes3mp-data-file=Bloodmoon.esm|43DD2132",
}


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / stage_wp1086.EBOOT_PATH, EBOOT_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1088 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1086"
        and source_result["explicit_session_selector"] == "single-player"
        and source_result["compact_ps3_linear_keyframes_enabled"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1088 source-stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1088 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1088 source file drifted: {relative}")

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
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        config_path = stage / CONFIG_PATH
        original_lines = config_path.read_text(encoding="utf-8").splitlines()
        observed = {line for line in original_lines if line in REMOVED_CONFIG_LINES}
        if observed != REMOVED_CONFIG_LINES:
            raise ValueError("WP-1088 expected GOTY registration lines drifted")
        filtered_lines = [line for line in original_lines if line not in REMOVED_CONFIG_LINES]
        filtered_lines.extend(
            (
                "",
                "# WP-1088 base-Morrowind memory-headroom diagnostic.",
                "# Tribunal and Bloodmoon remain present in owner storage but are not registered.",
            )
        )
        config_path.write_text("\n".join(filtered_lines) + "\n", encoding="utf-8")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        changed = sorted(
            relative
            for relative in set(source_entries) | set(output_entries)
            if source_entries.get(relative) != output_entries.get(relative)
        )
        if changed != [CONFIG_PATH.as_posix()]:
            raise AssertionError(f"WP-1088 changed unexpected payloads: {changed}")
        if output_entries[stage_wp1086.EBOOT_PATH.as_posix()] != EBOOT_SHA256:
            raise AssertionError("WP-1088 EBOOT changed")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1088",
                "purpose": (
                    "measure base-Morrowind office and exterior headroom without "
                    "resident Tribunal or Bloodmoon records"
                ),
                "source_work_package": "WP-1068",
                "source_stage_work_package": "WP-1086",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 377,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "eboot_sha256": EBOOT_SHA256,
                "same_eboot_as_wp1086": True,
                "base_morrowind_only": True,
                "registered_content": ["Morrowind.esm"],
                "registered_archives": ["Morrowind.bsa"],
                "deferred_expansion_content": ["Tribunal.esm", "Bloodmoon.esm"],
                "deferred_expansion_archives": ["Tribunal.bsa", "Bloodmoon.bsa"],
                "expansion_files_still_present_in_owner_storage": True,
                "final_expansion_support_claimed": False,
                "diagnostic_profile_only": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
                "only_payload_changes_from_wp1086": [CONFIG_PATH.as_posix()],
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
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1086.stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp1086.stage_wp1052.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        "WP1088_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
