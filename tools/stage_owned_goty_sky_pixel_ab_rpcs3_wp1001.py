#!/usr/bin/env python3
"""Stage paired owner-only WP1001 sky-enabled/suppressed RPCS3 variants."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp1001-owned-goty-sky-pixel-ab-rpcs3-v1"
)
CONFIG_MARKER = "# WP-1001 paired native sky pixel A/B diagnostic."
CONFIG_TITLE = "OpenMW PS3 WP-1001 paired native sky pixel A/B"
SKY_ROUTE_SENTINEL = Path("USRDIR/openmw/wp967-route-sky.enabled")
VARIANTS = ("sky-enabled", "sky-suppressed")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_variant(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    variant: str,
    force: bool,
) -> dict[str, object]:
    if variant not in VARIANTS:
        raise ValueError(f"Unsupported WP-1001 variant: {variant}")
    sky_enabled = variant == "sky-enabled"
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1001",
        config_marker=CONFIG_MARKER,
        config_title=CONFIG_TITLE,
        expected_eboot_sha256=stage_wp1000.EBOOT_SHA256,
        linked_elf_sha256=stage_wp1000.LINKED_ELF_SHA256,
        source_work_package="WP-1000 accepted exact native sky submissions",
        source_checkpoint="65930f4+WP1001-sky-pixel-ab",
        accepted_baseline_evidence=(
            "reports/runtime/wp1000-sky-native-rpcs3-0002"
        ),
        result_purpose=(
            "paired same-EBOOT ordinary door-route exterior readback with "
            f"native sky routing {variant}"
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "ab_pair": "wp1001-native-sky-pixel-contribution",
            "ab_variant": variant,
            "ab_only_stage_difference": SKY_ROUTE_SENTINEL.as_posix(),
            "route_sky_natively": sky_enabled,
            "sky_route_diagnostic_suppressed": not sky_enabled,
            "sky_native_submissions_required": sky_enabled,
            "sky_native_submissions_forbidden": not sky_enabled,
            "production_behavior_changed": False,
            "diagnostic_behavior_variant": True,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: (
                b"WP-1001 retains accepted terrain blend layer ordinal two.\n"
            ),
            stage_wp1000.THIRD_LAYER_SENTINEL: (
                b"WP-1001 retains accepted terrain blend layer ordinal three.\n"
            ),
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: (
                b"WP-1001 traces the exact live sky leaf contracts.\n"
            ),
            stage_wp1000.SKY_NATIVE_SENTINEL: (
                b"WP-1001 traces successful native sky submissions.\n"
            ),
        },
        route_sky_enabled=sky_enabled,
    )
    has_sky_sentinel = SKY_ROUTE_SENTINEL.name in result["enabled_sentinels"]
    if has_sky_sentinel != sky_enabled:
        raise AssertionError(f"WP-1001 {variant} sky route sentinel drifted")
    return result


def build_pair(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    enabled_root = output_root / VARIANTS[0]
    suppressed_root = output_root / VARIANTS[1]
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-1001 output already exists: {output_root}")

    enabled = build_variant(
        source_stage,
        eboot,
        enabled_root,
        data_root,
        profile_path,
        reference_audit_path,
        VARIANTS[0],
        force,
    )
    suppressed = build_variant(
        source_stage,
        eboot,
        suppressed_root,
        data_root,
        profile_path,
        reference_audit_path,
        VARIANTS[1],
        force,
    )

    enabled_entries = {
        path.as_posix(): digest
        for digest, path in stage_wp770.parse_manifest(
            enabled_root / "PAYLOAD-SHA256SUMS"
        )
    }
    suppressed_entries = {
        path.as_posix(): digest
        for digest, path in stage_wp770.parse_manifest(
            suppressed_root / "PAYLOAD-SHA256SUMS"
        )
    }
    sky_path = SKY_ROUTE_SENTINEL.as_posix()
    if enabled_entries.pop(sky_path, None) is None:
        raise AssertionError("WP-1001 enabled manifest lacks sky route sentinel")
    if sky_path in suppressed_entries:
        raise AssertionError("WP-1001 suppressed manifest retains sky route sentinel")
    if enabled_entries != suppressed_entries:
        difference = sorted(
            set(enabled_entries).symmetric_difference(suppressed_entries)
            | {
                path
                for path in set(enabled_entries).intersection(suppressed_entries)
                if enabled_entries[path] != suppressed_entries[path]
            }
        )
        raise AssertionError(
            "WP-1001 stage pair differs beyond sky route sentinel: "
            + ", ".join(difference)
        )

    pair = {
        "schema_version": 1,
        "work_package": "WP-1001",
        "source_checkpoint": "65930f4+WP1001-sky-pixel-ab",
        "variants": list(VARIANTS),
        "eboot_sha256": stage_wp1000.EBOOT_SHA256,
        "linked_elf_sha256": stage_wp1000.LINKED_ELF_SHA256,
        "only_stage_difference": sky_path,
        "common_payload_files": len(enabled_entries),
        "enabled_manifest_sha256": sha256_file(
            enabled_root / "PAYLOAD-SHA256SUMS"
        ),
        "suppressed_manifest_sha256": sha256_file(
            suppressed_root / "PAYLOAD-SHA256SUMS"
        ),
        "owner_content_tree_sha256": enabled["owned_content_tree_sha256"],
        "owner_content_hashes_match": (
            enabled["owned_content_tree_sha256"]
            == suppressed["owned_content_tree_sha256"]
        ),
        "production_behavior_changed": False,
        "physical_hardware_target": False,
    }
    if not pair["owner_content_hashes_match"]:
        raise AssertionError("WP-1001 owner content hashes differ")
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "result.json").write_text(
        json.dumps(pair, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return pair


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE
    )
    parser.add_argument("--eboot", type=Path, default=stage_wp1000.DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp895.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_pair(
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
