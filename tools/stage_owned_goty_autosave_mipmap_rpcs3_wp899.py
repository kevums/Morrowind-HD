#!/usr/bin/env python3
"""Stage the owner-only WP-899 single-player autosave RPCS3 gate."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sound_rpcs3_wp865 as stage_wp870


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = stage_wp895.DEFAULT_SOURCE_STAGE
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp899-forced-autosave-mipmap-runtime/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp899-owned-goty-autosave-mipmap-rpcs3"
)
DEFAULT_PROFILE = stage_wp895.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp895.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = "302f3c80fe40915e709c6831ce0ae4ffd679d61d15d3c9eb90b3e2b61b1c5562"
AUTOSAVE_SENTINEL_PATH = Path("USRDIR/openmw/wp899-autosave-mipmap.enabled")
AUTOSAVE_SENTINEL_DATA = b"WP-899 single-player autosave-mipmap diagnostic.\n"
CONFIG_MARKER = "# WP-899 owner-only GOTY autosave-mipmap RPCS3 diagnostic."
CONFIG_SUFFIX = (
    stage_wp895.CONFIG_SUFFIX.replace(stage_wp895.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP895", "OpenMW PS3 WP899")
)


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    eboot = eboot.resolve(strict=True)
    data_root = data_root.resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    entries = stage_wp895.validate_source(source_stage)
    if not eboot.is_file() or stage_wp895.sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-899 requires the exact mipmap-guard diagnostic EBOOT")

    free_source = output_root.parent / f".{output_root.name}.free-source"
    if free_source.exists():
        shutil.rmtree(free_source)
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-899 output already exists: {output_root}")
    if output_root.exists():
        stage_wp860._remove_output_tree(output_root)

    try:
        source_files = stage_wp895.create_free_source(
            source_stage, entries, eboot, free_source, True
        )
        expected_source_files = stage_wp895.EXPECTED_SOURCE_FILES + 1
        if source_files != expected_source_files:
            raise AssertionError(f"WP-899 free-source count drifted: {source_files}")
        staged = stage_wp860.build_stage(
            free_source / "stage",
            output_root,
            data_root,
            profile_path,
            reference_audit_path,
            False,
            config_suffix=CONFIG_SUFFIX,
            config_marker=CONFIG_MARKER,
            settings_profile=stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
            work_package="WP-899",
            purpose=(
                "owner-only GOTY single-player autosave survival after the "
                "OSG optional-mipmap-entry-point guard in RPCS3"
            ),
            source_work_package="WP-899 autosave-mipmap runtime",
            expected_eboot_sha256=EBOOT_SHA256,
            sound_enabled=True,
            sound_disable_scope=None,
            disable_idle_vanity=True,
            expected_source_files=expected_source_files,
            expected_free_stage_files=stage_wp860.EXPECTED_FREE_STAGE_FILES + 1,
            additional_sentinel_files={
                AUTOSAVE_SENTINEL_PATH: AUTOSAVE_SENTINEL_DATA,
            },
            result_metadata={
                "expected_session_mode": "SinglePlayer",
                "single_player_selection_sentinel": True,
                "osg_mipmap_entry_point_guarded": True,
                "autosave_survival_required": True,
                "autosave_sentinel": AUTOSAVE_SENTINEL_PATH.as_posix(),
                "ordinary_world_lit_visibility_required": True,
                "optional_vanilla_plus_stack_present": False,
                "certified_vanilla_plus_profile": False,
            },
        )
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-899",
            "mode": "single-player",
            "stage": "stage",
            "free_stage_files": staged["free_stage_files"],
            "eboot_bytes": staged["eboot_bytes"],
            "eboot_sha256": EBOOT_SHA256,
            "payload_manifest_sha256": stage_wp895.sha256_file(
                output_root / "PAYLOAD-SHA256SUMS"
            ),
            "owned_content_tree_sha256": staged["owned_content"]["tree_sha256"],
            "owner_content_linked_not_copied": True,
            "owner_source_paths_included": False,
            "distributable": False,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "autosave_sentinel": AUTOSAVE_SENTINEL_PATH.as_posix(),
        }
        (output_root / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return result
    finally:
        if free_source.exists():
            shutil.rmtree(free_source)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
