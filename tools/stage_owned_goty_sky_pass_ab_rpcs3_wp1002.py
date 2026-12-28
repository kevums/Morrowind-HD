#!/usr/bin/env python3
"""Stage WP1002 full, atmosphere-only, and no-sky RPCS3 variants."""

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
DEFAULT_EBOOT = (
    ROOT / "artifacts/diagnostics/wp1002-sky-pass-filter-nativepack-v1/EBOOT.BIN"
)
EBOOT_SHA256 = "d35c8d7460284d0cc971a063f9996587e70140d4b7ddca5f4080d2a932b9a513"
LINKED_ELF_SHA256 = "df44f3873fd1f89a1faff627a4b64cc51c36e0ef77f1714641f200696b004edf"
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp1002-owned-goty-sky-pass-ab-rpcs3-v1"
)
CONFIG_MARKER = "# WP-1002 paired native sky pass A/B diagnostic."
CONFIG_TITLE = "OpenMW PS3 WP-1002 paired native sky pass A/B"
SKY_ROUTE_SENTINEL = Path("USRDIR/openmw/wp967-route-sky.enabled")
SUPPRESS_CLOUDS_SENTINEL = Path(
    "USRDIR/openmw/wp1002-suppress-clouds.enabled"
)
VARIANTS = ("full-sky", "atmosphere-only", "no-sky")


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
        raise ValueError(f"Unsupported WP-1002 variant: {variant}")
    sky_enabled = variant != "no-sky"
    suppress_clouds = variant == "atmosphere-only"
    result = stage_wp969.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        "combined",
        force,
        work_package="WP-1002",
        config_marker=CONFIG_MARKER,
        config_title=CONFIG_TITLE,
        expected_eboot_sha256=EBOOT_SHA256,
        linked_elf_sha256=LINKED_ELF_SHA256,
        source_work_package="WP-1001 accepted native sky background pixels",
        source_checkpoint="e328836+WP1002-sky-pass-ab",
        accepted_baseline_evidence=(
            "reports/runtime/wp1001-sky-enabled-rpcs3-0002"
        ),
        result_purpose=(
            "same-EBOOT ordinary door-route readback with sky pass variant "
            + variant
        ),
        native_submission_enabled=True,
        extra_result_metadata={
            "ab_pair": "wp1002-native-sky-pass-contribution",
            "ab_variant": variant,
            "route_sky_natively": sky_enabled,
            "sky_route_diagnostic_suppressed": not sky_enabled,
            "cloud_submission_diagnostic_suppressed": suppress_clouds,
            "expected_native_sky_passes": (
                [0, 2] if variant == "full-sky"
                else [0] if variant == "atmosphere-only"
                else []
            ),
            "production_behavior_changed": False,
            "diagnostic_behavior_variant": True,
            "mutates_owner_content": False,
            "mutates_camera_or_collision": False,
            "physical_hardware_target": False,
        },
        additional_sentinel_files={
            stage_wp1000.SECOND_LAYER_SENTINEL: (
                b"WP-1002 retains accepted terrain blend layer ordinal two.\n"
            ),
            stage_wp1000.THIRD_LAYER_SENTINEL: (
                b"WP-1002 retains accepted terrain blend layer ordinal three.\n"
            ),
            stage_wp1000.SKY_LEAF_CONTRACT_SENTINEL: (
                b"WP-1002 traces the exact live sky leaf contracts.\n"
            ),
            stage_wp1000.SKY_NATIVE_SENTINEL: (
                b"WP-1002 traces successful native sky submissions.\n"
            ),
            **(
                {
                    SUPPRESS_CLOUDS_SENTINEL: (
                        b"WP-1002 omits only cloud backend submission.\n"
                    )
                }
                if suppress_clouds
                else {}
            ),
        },
        route_sky_enabled=sky_enabled,
    )
    sentinels = set(result["enabled_sentinels"])
    if (SKY_ROUTE_SENTINEL.name in sentinels) != sky_enabled:
        raise AssertionError(f"WP-1002 {variant} sky route sentinel drifted")
    if (SUPPRESS_CLOUDS_SENTINEL.name in sentinels) != suppress_clouds:
        raise AssertionError(f"WP-1002 {variant} cloud filter sentinel drifted")
    return result


def normalized_manifest(path: Path, remove: set[str]) -> dict[str, str]:
    entries = {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }
    for relative in remove:
        if entries.pop(relative, None) is None:
            raise AssertionError(f"WP-1002 expected manifest entry missing: {relative}")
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
        raise FileExistsError(f"WP-1002 output already exists: {output_root}")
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

    sky_path = SKY_ROUTE_SENTINEL.as_posix()
    suppress_path = SUPPRESS_CLOUDS_SENTINEL.as_posix()
    normalized = {
        "full-sky": normalized_manifest(
            output_root / "full-sky/PAYLOAD-SHA256SUMS", {sky_path}
        ),
        "atmosphere-only": normalized_manifest(
            output_root / "atmosphere-only/PAYLOAD-SHA256SUMS",
            {sky_path, suppress_path},
        ),
        "no-sky": normalized_manifest(
            output_root / "no-sky/PAYLOAD-SHA256SUMS", set()
        ),
    }
    if not (
        normalized["full-sky"]
        == normalized["atmosphere-only"]
        == normalized["no-sky"]
    ):
        raise AssertionError("WP-1002 normalized stage payloads differ")
    owner_hashes = {
        result["owned_content_tree_sha256"] for result in results.values()
    }
    if len(owner_hashes) != 1:
        raise AssertionError("WP-1002 owner content hashes differ")

    pair = {
        "schema_version": 1,
        "work_package": "WP-1002",
        "source_checkpoint": "e328836+WP1002-sky-pass-ab",
        "variants": list(VARIANTS),
        "eboot_sha256": EBOOT_SHA256,
        "linked_elf_sha256": LINKED_ELF_SHA256,
        "normalized_common_payload_files": len(normalized["full-sky"]),
        "variant_stage_differences": {
            "full-sky": [sky_path],
            "atmosphere-only": [sky_path, suppress_path],
            "no-sky": [],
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
