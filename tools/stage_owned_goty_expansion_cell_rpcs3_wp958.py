#!/usr/bin/env python3
"""Stage an exact WP957 image in an owned Tribunal or Bloodmoon cell."""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_graphics_quality_rpcs3_wp957 as stage_wp957
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = stage_wp957.DEFAULT_EBOOT
EBOOT_SHA256 = "05c148640f865c2d0e53087503a94bb4ad60c252700164ba257a2e7242cf5dfa"
DEFAULT_OUTPUT_PREFIX = ROOT / "artifacts/diagnostics/wp958-owned-goty"
CONFIG_MARKER = "# WP-958 owned expansion-cell RPCS3 gate."
RECORD_HEADER = struct.Struct("<4sIII")
SUBRECORD_HEADER = struct.Struct("<4sI")

EXPANSION_TARGETS = {
    "tribunal": {
        "master": "Tribunal.esm",
        "cell": "Mournhold Temple",
        "sentinel": Path("USRDIR/openmw/wp958-tribunal-cell.enabled"),
    },
    "bloodmoon": {
        "master": "Bloodmoon.esm",
        "cell": "Raven Rock, Mine Entrance",
        "sentinel": Path("USRDIR/openmw/wp958-bloodmoon-cell.enabled"),
    },
}


def read_cell_metadata(master_path: Path, target_cell: str) -> dict[str, int]:
    """Return unique target CELL flags and size data from an owned TES3 master."""
    data = master_path.resolve(strict=True).read_bytes()
    offset = 0
    matches: list[dict[str, int]] = []
    while offset + RECORD_HEADER.size <= len(data):
        record_name, record_size, _unused, _flags = RECORD_HEADER.unpack_from(
            data, offset
        )
        record_start = offset + RECORD_HEADER.size
        record_end = record_start + record_size
        if record_end > len(data):
            raise ValueError(f"truncated record in {master_path.name} at {offset}")
        if record_name == b"CELL":
            subrecord_offset = record_start
            cell_name: str | None = None
            cell_flags: int | None = None
            reference_count = 0
            while subrecord_offset + SUBRECORD_HEADER.size <= record_end:
                subrecord_name, subrecord_size = SUBRECORD_HEADER.unpack_from(
                    data, subrecord_offset
                )
                payload_start = subrecord_offset + SUBRECORD_HEADER.size
                payload_end = payload_start + subrecord_size
                if payload_end > record_end:
                    raise ValueError(
                        f"truncated CELL subrecord in {master_path.name}"
                    )
                if subrecord_name == b"FRMR":
                    reference_count += 1
                if subrecord_name == b"NAME" and cell_name is None:
                    cell_name = (
                        data[payload_start:payload_end]
                        .rstrip(b"\0")
                        .decode("cp1252", "strict")
                    )
                elif (
                    subrecord_name == b"DATA"
                    and subrecord_size >= 4
                    and cell_flags is None
                ):
                    (cell_flags,) = struct.unpack_from("<I", data, payload_start)
                subrecord_offset = payload_end
            if cell_name == target_cell:
                if cell_flags is None:
                    raise ValueError(f"CELL {target_cell!r} has no DATA flags")
                matches.append(
                    {
                        "flags": cell_flags,
                        "record_bytes": record_size,
                        "reference_count": reference_count,
                    }
                )
        offset = record_end
    if len(matches) != 1:
        raise ValueError(
            f"expected one CELL {target_cell!r} in {master_path.name}, "
            f"found {len(matches)}"
        )
    if matches[0]["flags"] & 0x01 == 0:
        raise ValueError(f"target CELL {target_cell!r} is not an interior")
    return matches[0]


def build_stage(
    expansion: str,
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    target = EXPANSION_TARGETS[expansion]
    master_name = str(target["master"])
    target_cell = str(target["cell"])
    target_metadata = read_cell_metadata(data_root / master_name, target_cell)

    config_suffix = (
        stage_wp957.CONFIG_SUFFIX.replace(stage_wp957.CONFIG_MARKER, CONFIG_MARKER)
        .replace("OpenMW PS3 WP-957", f"OpenMW PS3 WP-958 {expansion}")
        .replace("start=Unknown Shipwreck, Cabin", f"start={target_cell}")
    )
    if f"start={target_cell}" not in config_suffix:
        raise AssertionError("WP-958 target cell was not installed in openmw.cfg")

    result = stage_wp938.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        work_package="WP-958",
        purpose=(
            f"owner-only GOTY {expansion} exact-cell visible-world RPCS3 gate"
        ),
        source_work_package="WP-957 exact shared-engine image",
        source_checkpoint="a9bf7b3",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=config_suffix,
        config_marker=CONFIG_MARKER,
        result_purpose=f"{expansion} exact-cell activation and framebuffer gate",
        extra_result_metadata={
            "target_expansion": expansion,
            "target_master": master_name,
            "target_cell": target_cell,
            "target_cell_flags": target_metadata["flags"],
            "target_cell_is_interior": True,
            "target_cell_record_bytes": target_metadata["record_bytes"],
            "target_cell_reference_count": target_metadata["reference_count"],
            "exact_wp957_engine_image": True,
            "physical_ps3_evidence": False,
        },
        additional_sentinel_files={
            stage_wp957.DEFAULTS_SENTINEL: (
                b"WP-954 direct fopen-backed defaults.bin validation.\n"
            ),
            stage_wp957.QUALITY_SENTINEL: (
                b"WP-957 balanced graphics-quality runtime validation.\n"
            ),
            target["sentinel"]: (
                f"WP-958 {expansion} exact-cell validation.\n".encode("ascii")
            ),
        },
    )
    if not result["owner_content_linked_not_copied"]:
        raise AssertionError("WP-958 owner content was not linked")
    if not result["payload_manifest_excludes_game_content"]:
        raise AssertionError("WP-958 payload manifest contains game content")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expansion", choices=sorted(EXPANSION_TARGETS), required=True)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or Path(
        f"{DEFAULT_OUTPUT_PREFIX}-{args.expansion}-cell-rpcs3"
    )
    result = build_stage(
        args.expansion,
        args.source_stage,
        args.eboot,
        output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
