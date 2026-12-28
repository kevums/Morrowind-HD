#!/usr/bin/env python3
"""Stage WP1005 same-EBOOT cloud front-face control and compensation variants."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sky_native_rpcs3_wp1000 as stage_wp1000
import stage_owned_goty_cloud_contract_rpcs3_wp1003 as stage_wp1003
import stage_owned_goty_cloud_raster_candidates_rpcs3_wp1004 as stage_wp1004
import stage_owned_goty_terrain_blend_contract_rpcs3_wp969 as stage_wp969


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp1005-cloud-front-face-ab-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "eab0a7ba880f812c33d022344bf0bccc9ae7e24e06506a360e028ad6048f9ab6"
LINKED_ELF_SHA256 = "af387e7a25b99111f112cf4c54818c4904e6a042a805065ba20467fa317878f3"
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp1005-owned-goty-cloud-front-face-ab-rpcs3-v1"
)
CONFIG_MARKER = "# WP-1005 paired cloud front-face compensation A/B."
TRACE_SENTINEL = Path("USRDIR/openmw/wp1005-cloud-front-face-trace.enabled")
COMPENSATION_SENTINEL = Path(
    "USRDIR/openmw/wp1005-cloud-front-face-compensation.enabled"
)
VARIANTS = ("control", "compensated")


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
        raise ValueError(f"Unsupported WP-1005 variant: {variant}")
    compensated = variant == "compensated"
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1005",
        config_marker=CONFIG_MARKER,
        config_title="OpenMW PS3 WP-1005 cloud front-face A/B",
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1004 isolated cloud front-face cull mismatch",
        source_checkpoint="15edece+WP1005-cloud-front-face-ab",
        accepted_baseline_evidence=(
            "reports/runtime/wp1004-cloud-raster-candidates-rpcs3-0001"
        ),
        result_purpose=(
            "same-EBOOT ordinary route with cloud front-face variant " + variant
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "ab_pair": "wp1005-cloud-negative-y-front-face-compensation",
            "ab_variant": variant,
            "cloud_front_face_trace_enabled": True,
            "cloud_front_face_compensation_enabled": compensated,
            "cloud_front_face_compensation_scope": "sky-pass-2-only",
            "wp1002_cloud_suppression_enabled": False,
            "production_behavior_changed": False,
            "diagnostic_behavior_variant": compensated,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: (
                b"WP-1005 retains accepted terrain blend layer ordinal two.\n"
            ),
            stage_wp1000.THIRD_LAYER_SENTINEL: (
                b"WP-1005 retains accepted terrain blend layer ordinal three.\n"
            ),
            stage_wp1000.ENVIRONMENT_CENSUS_SENTINEL: (
                b"WP-1005 retains the accepted sky and terrain route census.\n"
            ),
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: (
                b"WP-1005 retains exact live sky leaf tracing.\n"
            ),
            stage_wp1000.SKY_NATIVE_SENTINEL: (
                b"WP-1005 retains successful native sky submission tracing.\n"
            ),
            stage_wp1003.CLOUD_CONTRACT_SENTINEL: (
                b"WP-1005 retains the cloud input and clip trace.\n"
            ),
            stage_wp1004.RASTER_CANDIDATES_SENTINEL: (
                b"WP-1005 retains cloud raster-candidate classification.\n"
            ),
            TRACE_SENTINEL: (
                b"WP-1005 traces source and applied cloud front winding.\n"
            ),
            **(
                {
                    COMPENSATION_SENTINEL: (
                        b"WP-1005 compensates pass 2 front winding for negative Y.\n"
                    )
                }
                if compensated
                else {}
            ),
        },
        route_sky_enabled=True,
    )
    sentinels = set(result["enabled_sentinels"])
    if TRACE_SENTINEL.name not in sentinels:
        raise AssertionError(f"WP-1005 {variant} trace sentinel missing")
    if (COMPENSATION_SENTINEL.name in sentinels) != compensated:
        raise AssertionError(f"WP-1005 {variant} compensation sentinel drifted")
    if "wp1002-suppress-clouds.enabled" in sentinels:
        raise AssertionError(f"WP-1005 {variant} inherited cloud suppression")
    return result


def normalized_manifest(path: Path, remove: set[str]) -> dict[str, str]:
    entries = {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }
    for relative in remove:
        if entries.pop(relative, None) is None:
            raise AssertionError(f"WP-1005 expected manifest entry missing: {relative}")
    return entries


def build_pair(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-1005 output already exists: {output_root}")
    results = {
        variant: build_variant(
            source_stage,
            eboot,
            output_root / variant,
            data_root,
            profile_path,
            reference_audit_path,
            variant,
            force,
        )
        for variant in VARIANTS
    }
    compensation_path = COMPENSATION_SENTINEL.as_posix()
    normalized = {
        "control": normalized_manifest(
            output_root / "control/PAYLOAD-SHA256SUMS", set()
        ),
        "compensated": normalized_manifest(
            output_root / "compensated/PAYLOAD-SHA256SUMS",
            {compensation_path},
        ),
    }
    if normalized["control"] != normalized["compensated"]:
        raise AssertionError("WP-1005 normalized stage payloads differ")
    owner_hashes = {
        result["owned_content_tree_sha256"] for result in results.values()
    }
    if len(owner_hashes) != 1:
        raise AssertionError("WP-1005 owner content hashes differ")
    pair = {
        "schema_version": 1,
        "work_package": "WP-1005",
        "source_checkpoint": "15edece+WP1005-cloud-front-face-ab",
        "variants": list(VARIANTS),
        "eboot_sha256": EBOOT_SHA256,
        "linked_elf_sha256": LINKED_ELF_SHA256,
        "normalized_common_payload_files": len(normalized["control"]),
        "variant_stage_differences": {
            "control": [],
            "compensated": [compensation_path],
        },
        "manifest_sha256": {
            variant: sha256_file(output_root / variant / "PAYLOAD-SHA256SUMS")
            for variant in VARIANTS
        },
        "owner_content_tree_sha256": owner_hashes.pop(),
        "owner_content_hashes_match": True,
        "production_behavior_changed": False,
        "physical_hardware_target": False,
    }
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
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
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
