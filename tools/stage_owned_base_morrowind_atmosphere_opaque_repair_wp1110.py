#!/usr/bin/env python3
"""Stage the release-default two-sided opaque atmosphere repair."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_atmosphere_cull_repair_wp1109 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1110-owned-base-morrowind-atmosphere-opaque-repair-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1110-atmosphere-opaque-repair-nativepack-v1"
RAW_SHA256 = "11285eebb7cce3fa057887875d554bef8a705f15e1ad2bd8dfa4709e6027a738"
LINKED_SHA256 = "09815faf1f88ee98d0a5757e2f433f056774ebd6e28c52cc7c30146925e7d454"
EBOOT_SHA256 = "af82b04af50eaf639a8498e40a80299e3af0e632709924c6b49e20ac56f4645c"
LINKED_ELF_NAME = "openmw-wp1110-linked.elf"


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.RAW_SHA256 = RAW_SHA256
    base.LINKED_SHA256 = LINKED_SHA256
    base.EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = LINKED_ELF_NAME
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "atmosphere_cull_repair_release_default",
        "wp1109_raw_openmw_sha256", "wp1109_linked_elf_sha256",
        "wp1109_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1110",
        "purpose": "Restore production atmosphere with a two-sided opaque pass while preserving cloud and world raster state",
        "atmosphere_opaque_repair_release_default": True,
        "atmosphere_pass0_source_cull_mode": "back",
        "atmosphere_pass0_applied_cull_mode": "none",
        "atmosphere_pass0_source_blend_mode": "alpha",
        "atmosphere_pass0_applied_blend_mode": "disabled",
        "cloud_pass2_cull_mode_preserved": True,
        "cloud_pass2_blend_mode_preserved": True,
        "non_sky_cull_mode_preserved": True,
        "non_sky_blend_mode_preserved": True,
        "sky_routing_changed": False,
        "sky_shader_changed": False,
        "production_repair_enabled": True,
        "correct_sky_rendering_claimed": False,
        "wp1110_raw_openmw_sha256": RAW_SHA256,
        "wp1110_linked_elf_sha256": LINKED_SHA256,
        "wp1110_eboot_sha256": EBOOT_SHA256,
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
        f"WP1110_STAGE_COMPLETE output={output_root} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
