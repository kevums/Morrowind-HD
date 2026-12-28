#!/usr/bin/env python3
"""Stage the bounded 3x3 base-Morrowind exterior terrain ring."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_atmosphere_late_reassert_wp1111 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1112-owned-base-morrowind-bounded-terrain-ring-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1112-bounded-terrain-ring-nativepack-v1"
RAW_SHA256 = "653328792062dd063428cd403fbecfe92672ba5e7c05a307274b5c2573039735"
LINKED_SHA256 = "7031022a747aaedea4495a4cdf78a509445c71402bc1725efed225b95035dbcd"
EBOOT_SHA256 = "d8f3f971536f3b952ea6262501222f08e628b2f24ca4e83d93bd590c5e1ec8e0"
LINKED_ELF_NAME = "openmw-wp1112-linked.elf"


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.RAW_SHA256 = RAW_SHA256
    base.LINKED_SHA256 = LINKED_SHA256
    base.EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = LINKED_ELF_NAME
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "wp1111_raw_openmw_sha256", "wp1111_linked_elf_sha256",
        "wp1111_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1112",
        "purpose": "Restore a 3x3 exterior LAND ring while keeping neighbor object residency initially empty and globally memory-gated",
        "bounded_terrain_ring_release_default": True,
        "exterior_active_grid_radius": 1,
        "exterior_active_cell_capacity": 9,
        "player_cell_initial_reference_minimum": 8,
        "player_cell_initial_reference_maximum": 20,
        "neighbor_cell_initial_references": 0,
        "neighbor_land_enabled": True,
        "neighbor_reference_registration_enabled": True,
        "dynamic_reference_activation_radius": 2048.0,
        "dynamic_reference_activation_budget": 8,
        "dynamic_reference_activation_memory_floor_bytes": 8 * 1024 * 1024,
        "atmosphere_late_reassert_preserved": True,
        "correct_broad_world_rendering_claimed": False,
        "full_exterior_streaming_claimed": False,
        "wp1112_raw_openmw_sha256": RAW_SHA256,
        "wp1112_linked_elf_sha256": LINKED_SHA256,
        "wp1112_eboot_sha256": EBOOT_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "eboot_sha256": EBOOT_SHA256,
    })
    (output_root / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    result = build_stage(output_root, args.data_root, args.profile,
                         args.reference_audit, args.force)
    print(
        f"WP1112_STAGE_COMPLETE output={output_root} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
