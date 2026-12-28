#!/usr/bin/env python3
"""Stage a panorama-armed pass-0 cull/shader discriminator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_atmosphere_depth_blend_atlas_wp1107 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1108-owned-base-morrowind-atmosphere-cull-shader-atlas-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1108-atmosphere-cull-shader-atlas-nativepack-v1"
RAW_SHA256 = "c2a2cd30da37645bb919a8591b288d2330e21e288e447e549e2b182ed52e1de7"
LINKED_SHA256 = "d89fbfbf95b03693d0e136151aae6e6ca32a659f6489fd6b9acb34f95e6d3651"
EBOOT_SHA256 = "14afdccc0344cfcf1f94e56448851c95717f37807a20102fa66fd0996abe48a5"
SENTINELS = {
    Path("USRDIR/openmw/wp1108-atmosphere-cull-shader-atlas.enabled"):
        b"WP-1108 separates pass-0 culling from production fragment output.\n",
}


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.WP1107_RAW_ELF_SHA256 = RAW_SHA256
    base.WP1107_LINKED_ELF_SHA256 = LINKED_SHA256
    base.WP1107_EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = "openmw-wp1108-linked.elf"
    base.TRACE_SENTINELS = SENTINELS
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "atmosphere_depth_blend_atlas_enabled", "passive_control_capture",
        "same_packet_condition_draws", "atlas_front_winding",
        "wp1107_raw_openmw_sha256", "wp1107_linked_elf_sha256",
        "wp1107_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1108",
        "purpose": "Separate pass-0 RSX culling from production fragment output at the Seyda Neen panorama",
        "atmosphere_cull_shader_atlas_enabled": True,
        "panorama_camera_armed": True,
        "passive_control_capture": True,
        "same_packet_condition_draws": 4,
        "cull_disabled_for_atlas": True,
        "production_and_constant_fragment_compared": True,
        "source_state_restored": True,
        "cloud_pass_affected": False,
        "production_repair_enabled": False,
        "wp1108_raw_openmw_sha256": RAW_SHA256,
        "wp1108_linked_elf_sha256": LINKED_SHA256,
        "wp1108_eboot_sha256": EBOOT_SHA256,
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
    print(f"WP1108_STAGE_COMPLETE output={output_root} files={result['stage_files']} manifest={result['payload_manifest_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
