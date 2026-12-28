#!/usr/bin/env python3
"""Stage release-default stationary local scenery settling."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_bounded_simple_water_wp1113 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1114-owned-base-morrowind-stationary-local-settling-rpcs3-v2"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1114-stationary-local-settling-nativepack-v2"
RAW_SHA256 = "870b5405d217ad8727637c19751800e345b6f6828c5a2cedae0da877bece9744"
LINKED_SHA256 = "ce304e3f7bd2a67a78d58c082a19785e5f4556dd8a3cd6788f11d0588f9ff562"
EBOOT_SHA256 = "e571e40a21196b51b7064bba59cc399c889ec457fdaeb87b03ccc48097747874"


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.RAW_SHA256 = RAW_SHA256
    base.LINKED_SHA256 = LINKED_SHA256
    base.EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = "openmw-wp1114-linked.elf"
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "wp1113_raw_openmw_sha256", "wp1113_linked_elf_sha256",
        "wp1113_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1114",
        "purpose": "Settle nearby scenery while the player is stationary instead of requiring 256-unit movement steps",
        "stationary_local_settling_release_default": True,
        "stationary_local_resident_target": 96,
        "stationary_local_activation_radius": 2048.0,
        "stationary_local_activation_budget": 8,
        "stationary_local_memory_floor_bytes": 8 * 1024 * 1024,
        "stationary_movement_gate_bypassed": True,
        "stationary_candidate_required": True,
        "stationary_settling_armed_after_chargen_resume": True,
        "bounded_simple_water_preserved": True,
        "bounded_terrain_ring_preserved": True,
        "correct_broad_world_rendering_claimed": False,
        "full_exterior_streaming_claimed": False,
        "wp1114_raw_openmw_sha256": RAW_SHA256,
        "wp1114_linked_elf_sha256": LINKED_SHA256,
        "wp1114_eboot_sha256": EBOOT_SHA256,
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
        f"WP1114_STAGE_COMPLETE output={output_root} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
