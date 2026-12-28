#!/usr/bin/env python3
"""Stage the release-default late atmosphere state/program reassert."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_atmosphere_opaque_repair_wp1110 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1111-owned-base-morrowind-atmosphere-late-reassert-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1111-atmosphere-late-reassert-nativepack-v1"
RAW_SHA256 = "978315b0e6e3547beb8df2a2dab34d8aa31a070a474db2ec3b9e46f5afd0842f"
LINKED_SHA256 = "f253f083a21d7550680fee64a590820c0028bc7600d7979a9fd5ef72a73bdede"
EBOOT_SHA256 = "297eb559c7bd410f8982878a66d2129592c8346d96a63adb90b3b912928f7c22"
LINKED_ELF_NAME = "openmw-wp1111-linked.elf"


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.RAW_SHA256 = RAW_SHA256
    base.LINKED_SHA256 = LINKED_SHA256
    base.EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = LINKED_ELF_NAME
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "atmosphere_opaque_repair_release_default",
        "wp1110_raw_openmw_sha256", "wp1110_linked_elf_sha256",
        "wp1110_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1111",
        "purpose": "Restore the two-sided opaque atmosphere by reasserting its fragment program and raster state after texture binding",
        "atmosphere_late_reassert_release_default": True,
        "atmosphere_pass0_source_cull_mode": "back",
        "atmosphere_pass0_applied_cull_mode": "none",
        "atmosphere_pass0_source_blend_mode": "alpha",
        "atmosphere_pass0_applied_blend_mode": "disabled",
        "atmosphere_pass0_fragment_program_reasserted": "sky",
        "atmosphere_pass0_reassert_after_texture_binding": True,
        "atmosphere_pass0_depth_test_reasserted": True,
        "atmosphere_pass0_depth_compare_reasserted": "less_or_equal",
        "atmosphere_pass0_depth_write_reasserted": False,
        "cloud_pass2_late_path_preserved": True,
        "non_sky_path_preserved": True,
        "sky_routing_changed": False,
        "sky_shader_changed": False,
        "production_repair_enabled": True,
        "correct_sky_rendering_claimed": False,
        "wp1111_raw_openmw_sha256": RAW_SHA256,
        "wp1111_linked_elf_sha256": LINKED_SHA256,
        "wp1111_eboot_sha256": EBOOT_SHA256,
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
        f"WP1111_STAGE_COMPLETE output={output_root} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
