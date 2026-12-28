#!/usr/bin/env python3
"""Create the owner-safe WP939 physical single-player video-handoff stage."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860


ROOT = Path(__file__).resolve().parents[1]
ICONS_ROOT = ROOT.parent / "ICONS"
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp938-owned-goty-adopted-video-handoff-rpcs3"
)
SOURCE_STAGE = SOURCE_ROOT / "stage"
SOURCE_MANIFEST = SOURCE_ROOT / "PAYLOAD-SHA256SUMS"
SOURCE_MANIFEST_SHA256 = (
    "3ae05694c7841985365bb4fa76dc61e6772ee64b52529bfb5a97f290ea74cc50"
)
EBOOT_SHA256 = "f3f4fbd0d138b89ca89981c49c1ab6a03b984d122dd8b095bde05188fcbf4ed7"
CONFIG_SHA256 = "8a024f94bcedbc40abdeb64936ce7a38fcb565ad492343e1401a5f963b08faca"
CONTENT_TREE_SHA256 = "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a"
SESSION_SELECTOR = Path("USRDIR/openmw/session-mode.txt")
EXPECTED_SENTINELS = {
    Path("USRDIR/openmw/wp800-native-world-readback.enabled"),
    Path("USRDIR/openmw/wp810-content-memory.enabled"),
    Path("USRDIR/openmw/wp894-single-player.enabled"),
}
CONTENT_EXTENSIONS = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
BRANDING_ASSETS = {
    "ICON0.PNG": (32753, "16ae17996eded75bfbdc2027eb04c37823d418be44b649a7680a4511c50e98eb"),
    "ICON1.PAM": (1302528, "1939bbb8cf760c424e74b28b46bdf03da72edb7a9a10eae5d38a37a25202bdfe"),
    "PIC1.PNG": (3483303, "40f280c80c650e17c8d483fbfe44ad44bf5d41a16351f9115f427b076cf00bfa"),
    "SND0.AT3": (742032, "6e7cc57f8e126031262cd3cc10461a5e0ba6a85bb27d670233be31a58bbe8fe1"),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest_for(stage: Path) -> list[tuple[str, Path]]:
    return [
        (sha256_file(path), path.relative_to(stage))
        for path in sorted(item for item in stage.rglob("*") if item.is_file())
    ]


def build_stage(
    host_tools: Path,
    output_root: Path,
    force: bool,
    *,
    source_root: Path = SOURCE_ROOT,
    source_manifest_sha256: str = SOURCE_MANIFEST_SHA256,
    eboot_sha256: str = EBOOT_SHA256,
    config_sha256: str = CONFIG_SHA256,
    work_package: str = "WP-939",
    source_checkpoint: str = "f332329",
    source_work_package: str = "WP-938",
    title: str = "OpenMW PS3 WP939 SP VIDEO HANDOFF",
    version: str = "01.75",
    param_xml: Path | None = None,
    rpcs3_evidence: str = "reports/runtime/wp938-owned-goty-adopted-video-handoff-rpcs3-0002",
    durable_confirmation_trace: str | None = None,
    durable_engine_trace: str | None = None,
    durable_constructor_trace: str | None = None,
    durable_sdl_initialization_trace: str | None = None,
    durable_sdl_video_trace: str | None = None,
    expected_source_files: int = 369,
    expected_sentinels: set[Path] | None = None,
    expected_session_selector: bytes | None = b"single-player\n",
    extra_result_metadata: dict[str, object] | None = None,
) -> dict[str, object]:
    output_root = stage_wp770.validate_output_root(output_root)
    source_stage = (source_root / "stage").resolve(strict=True)
    source_manifest = (source_root / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    param_xml = param_xml or ROOT / "config/param-openmw-wp939-single-player-video-handoff.xml"
    host_tools = host_tools.resolve(strict=True)
    if sha256_file(source_manifest) != source_manifest_sha256:
        raise ValueError(f"{source_work_package} source manifest drifted")
    source_entries = stage_wp770.parse_manifest(source_manifest)
    if len(source_entries) != expected_source_files:
        raise ValueError(f"{source_work_package} source file count drifted")
    if sha256_file(source_stage / "USRDIR/EBOOT.BIN") != eboot_sha256:
        raise ValueError(f"{source_work_package} repaired EBOOT drifted")
    if sha256_file(source_stage / "USRDIR/openmw/openmw.cfg") != config_sha256:
        raise ValueError(f"{source_work_package} owner-cabin config drifted")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"output already exists: {output_root}")
    for path in (building, output_root if force else None):
        if path is not None and path.exists():
            stage_wp860._remove_output_tree(path)
    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for expected_hash, relative in source_entries:
            if relative == Path("PARAM.SFO"):
                continue
            source = source_stage / relative
            if sha256_file(source) != expected_hash:
                raise ValueError(f"{source_work_package} source file drifted: {relative}")
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        subprocess.run(
            [
                sys.executable,
                str(host_tools / "sfo.py"),
                "--title",
                title,
                "--appid",
                "OMWP00010",
                "-f",
                str(param_xml),
                str(stage / "PARAM.SFO"),
            ],
            check=True,
        )
        branding: list[dict[str, object]] = []
        for name, (expected_bytes, expected_hash) in BRANDING_ASSETS.items():
            source = (ICONS_ROOT / name).resolve(strict=True)
            if source.stat().st_size != expected_bytes or sha256_file(source) != expected_hash:
                raise ValueError(f"owner-provided branding asset drifted: {name}")
            shutil.copy2(source, stage / name)
            branding.append({"path": name, "bytes": expected_bytes, "sha256": expected_hash})

        selector = stage / SESSION_SELECTOR
        if expected_session_selector is None:
            if selector.exists():
                raise AssertionError(
                    f"{work_package} must leave the legacy selector absent"
                )
        elif selector.read_bytes() != expected_session_selector:
            raise AssertionError(
                f"{work_package} explicit single-player selector drifted"
            )
        enabled_sentinels = {
            path.relative_to(stage) for path in stage.rglob("*.enabled") if path.is_file()
        }
        expected_sentinels = expected_sentinels or EXPECTED_SENTINELS
        if enabled_sentinels != expected_sentinels:
            raise AssertionError(
                f"{work_package} sentinel set drifted: "
                + ", ".join(str(path) for path in sorted(enabled_sentinels))
            )
        if any(
            path.suffix.casefold() in CONTENT_EXTENSIONS
            for path in stage.rglob("*")
            if path.is_file()
        ):
            raise AssertionError(f"{work_package} hardware update contains game or mod content")
        if any(path.is_symlink() for path in stage.rglob("*")):
            raise AssertionError(f"{work_package} hardware update contains a symlink")

        entries = manifest_for(stage)
        manifest_path = building / "PAYLOAD-SHA256SUMS"
        manifest_path.write_text(
            "".join(f"{digest}  ./{relative.as_posix()}\n" for digest, relative in entries),
            encoding="utf-8",
            newline="\n",
        )
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": work_package,
            "source_checkpoint": source_checkpoint,
            "source_work_package": source_work_package,
            "automatic_session_mode": "SinglePlayer",
            "explicit_session_selector": (
                "absent" if expected_session_selector is None else "single-player"
            ),
            "expected_scene": "Unknown Shipwreck, Cabin",
            "title": title,
            "title_id": "OMWP00010",
            "version": version,
            "stage": "stage",
            "stage_files": len(entries),
            "payload_manifest_sha256": sha256_file(manifest_path),
            "eboot_bytes": (stage / "USRDIR/EBOOT.BIN").stat().st_size,
            "eboot_sha256": eboot_sha256,
            "config_sha256": config_sha256,
            "owned_content_tree_sha256": CONTENT_TREE_SHA256,
            "requires_installed_wp620_owner_content": True,
            "owned_content_included": False,
            "bethesda_game_data_included": False,
            "owner_provided_branding_assets_included": True,
            "owner_provided_branding_assets": branding,
            "distributable": False,
            "diagnostic_draw_or_shader_sentinel_present": False,
            "mono_eye_targets_skipped": True,
            "mono_local_rsx_bytes_avoided": 14745600,
            "durable_rsx_initialization_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt"
            ),
            "durable_video_transition_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt"
            ),
            "automatic_input_profile": "DualShock3",
            "automatic_display_profile": "720p60",
            "automatic_presentation_filter": "OFF",
            "physical_hardware_target": True,
            "rpcs3_exact_runtime_and_config_evidence": (
                rpcs3_evidence
            ),
            "rpcs3_is_not_physical_proof": True,
        }
        if durable_confirmation_trace is not None:
            result["durable_video_confirmation_trace"] = durable_confirmation_trace
        if durable_engine_trace is not None:
            result["durable_engine_entry_trace"] = durable_engine_trace
        if durable_constructor_trace is not None:
            result["durable_engine_constructor_trace"] = durable_constructor_trace
        if durable_sdl_initialization_trace is not None:
            result["durable_sdl_initialization_trace"] = (
                durable_sdl_initialization_trace
            )
        if durable_sdl_video_trace is not None:
            result["durable_sdl_video_trace"] = durable_sdl_video_trace
        if extra_result_metadata is not None:
            result.update(extra_result_metadata)
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(building, output_root)
        return result
    except BaseException:
        if building.exists():
            stage_wp860._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "artifacts/diagnostics/wp939-single-player-video-handoff-hardware",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build_stage(args.host_tools, args.output_root, args.force), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
