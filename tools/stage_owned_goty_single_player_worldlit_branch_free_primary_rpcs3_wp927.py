#!/usr/bin/env python3
"""Stage the owner-only WP-927 branch-free production WorldLit primary probe."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_single_player_world_diagnostic_lighting_rpcs3_wp910 as wp910


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = wp910.DEFAULT_SOURCE_STAGE
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp927-worldlit-branch-free-primary-runtime/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp927-owned-goty-single-player-worldlit-"
    "branch-free-primary-rpcs3"
)
DEFAULT_PROFILE = wp910.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = wp910.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = "4eee10459e0e2dc5cf00d4df95731da18e6f2f5f504a0ccbd163d22c94cdb423"


def _rewrite_metadata(output_root: Path, result: dict[str, object]) -> None:
    shared = {
        "work_package": "WP-927",
        "purpose": (
            "owner-GOTY production WorldLit branch-free primary triangle A/B"
        ),
        "source_work_package": "WP-927 branch-free WorldLit primary runtime",
        "runtime_worldlit_vertex_program": "world_lit_branch_free_primary",
        "canonical_wp120_worldlit_source_unchanged": True,
        "all_point_primary_slots_required": True,
        "directional_specular_required": True,
        "point_light_specular_required": False,
        "point_light_specular_gate": "open",
        "vertex_branch_instruction_allowed": False,
        "vertex_relative_address_instruction_allowed": False,
        "ordinary_world_lit_visibility_claimed": False,
        "physical_hardware_target": False,
    }
    result.update(shared)
    (output_root / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    verification_path = output_root / "STAGE-VERIFICATION.json"
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    verification.update(shared)
    verification_path.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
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
    previous_hash = wp910.EBOOT_SHA256
    wp910.EBOOT_SHA256 = EBOOT_SHA256
    try:
        result = wp910.build_stage(
            source_stage,
            eboot,
            output_root,
            data_root,
            profile_path,
            reference_audit_path,
            force,
        )
    finally:
        wp910.EBOOT_SHA256 = previous_hash
    output_root = output_root.resolve(strict=True)
    _rewrite_metadata(output_root, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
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
