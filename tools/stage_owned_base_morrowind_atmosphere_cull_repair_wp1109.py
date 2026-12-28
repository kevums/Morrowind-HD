#!/usr/bin/env python3
"""Stage the release-default two-sided atmosphere repair."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import stage_owned_base_morrowind_atmosphere_depth_blend_atlas_wp1107 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1109-owned-base-morrowind-atmosphere-cull-repair-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1109-atmosphere-cull-repair-nativepack-v2"
RAW_SHA256 = "6f0382231334dda390d9d7c8e6514e101f39049629f8c966a3ed66fab018a1c1"
LINKED_SHA256 = "2e5717740fb154420dc2fc9bd0794391abc73ec2e5c7db7b7f57c301adc83b73"
EBOOT_SHA256 = "20cfa80fbe491736d86d76424f5bbbab1f354f39d4bb54f0443ea01b16e0b87c"
LINKED_ELF_NAME = "openmw-wp1109-linked.elf"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.WP1107_RAW_ELF_SHA256 = RAW_SHA256
    base.WP1107_LINKED_ELF_SHA256 = LINKED_SHA256
    base.WP1107_EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = LINKED_ELF_NAME
    base.TRACE_SENTINELS = {}
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "atmosphere_depth_blend_atlas_enabled", "passive_control_capture",
        "same_packet_condition_draws", "atlas_front_winding",
        "wp1107_raw_openmw_sha256", "wp1107_linked_elf_sha256",
        "wp1107_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1109",
        "purpose": "Restore the production atmosphere pass with a two-sided PS3 packet while preserving cloud and world culling",
        "stage_files": 387,
        "payload_manifest_sha256": sha256_file(output_root / "PAYLOAD-SHA256SUMS"),
        "atmosphere_cull_repair_release_default": True,
        "atmosphere_pass0_source_cull_mode": "back",
        "atmosphere_pass0_applied_cull_mode": "none",
        "cloud_pass2_cull_mode_preserved": True,
        "non_sky_cull_mode_preserved": True,
        "sky_routing_changed": False,
        "sky_shader_changed": False,
        "production_repair_enabled": True,
        "correct_sky_rendering_claimed": False,
        "wp1109_raw_openmw_sha256": RAW_SHA256,
        "wp1109_linked_elf_sha256": LINKED_SHA256,
        "wp1109_eboot_sha256": EBOOT_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "eboot_sha256": EBOOT_SHA256,
        "only_payload_changes_from_wp1103": ["USRDIR/EBOOT.BIN"],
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
        f"WP1109_STAGE_COMPLETE output={output_root} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
