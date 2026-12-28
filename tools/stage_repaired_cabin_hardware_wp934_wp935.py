#!/usr/bin/env python3
"""Create owner-safe WP934/WP935 physical-test stages from the WP933 payload."""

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
    "artifacts/diagnostics/wp933-owned-goty-single-player-world-repaired-ab-rpcs3"
)
SOURCE_STAGE = SOURCE_ROOT / "stage"
SOURCE_MANIFEST = SOURCE_ROOT / "PAYLOAD-SHA256SUMS"
SOURCE_MANIFEST_SHA256 = (
    "7d12d22f68730a97e016d108e4c434b2ddbeea114101f831aab1287c470861e3"
)
EBOOT_SHA256 = "ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf"
CONFIG_SHA256 = "82728ef082eea1b648ee85ee7f32b697e0eca60059f7fb57f3abdeddb8085977"
CONTENT_TREE_SHA256 = "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a"
COMMON_SENTINELS = {
    Path("USRDIR/openmw/wp800-native-world-readback.enabled"),
    Path("USRDIR/openmw/wp810-content-memory.enabled"),
}
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
AB_SENTINEL = Path("USRDIR/openmw/wp903-single-player-world-ab.enabled")
CONTENT_EXTENSIONS = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
BRANDING_ASSETS = {
    "ICON0.PNG": (32753, "16ae17996eded75bfbdc2027eb04c37823d418be44b649a7680a4511c50e98eb"),
    "ICON1.PAM": (1302528, "1939bbb8cf760c424e74b28b46bdf03da72edb7a9a10eae5d38a37a25202bdfe"),
    "PIC1.PNG": (3483303, "40f280c80c650e17c8d483fbfe44ad44bf5d41a16351f9115f427b076cf00bfa"),
    "SND0.AT3": (742032, "6e7cc57f8e126031262cd3cc10461a5e0ba6a85bb27d670233be31a58bbe8fe1"),
}


SESSION = {
    "single-player": {
        "work_package": "WP-934",
        "version": "01.72",
        "title": "OpenMW PS3 WP934 SP CABIN",
        "sfo": ROOT / "config/param-openmw-wp934-single-player-cabin.xml",
        "output": ROOT / "artifacts/diagnostics/wp934-single-player-cabin-hardware-rpcs3",
        "sentinels": COMMON_SENTINELS | {SINGLE_PLAYER_SENTINEL},
    },
    "tes3mp": {
        "work_package": "WP-935",
        "version": "01.73",
        "title": "OpenMW PS3 WP935 MP CABIN",
        "sfo": ROOT / "config/param-openmw-wp935-tes3mp-cabin.xml",
        "output": ROOT / "artifacts/diagnostics/wp935-tes3mp-cabin-hardware-rpcs3",
        "sentinels": COMMON_SENTINELS,
    },
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest_for(stage: Path) -> list[tuple[str, Path]]:
    entries: list[tuple[str, Path]] = []
    for path in sorted(item for item in stage.rglob("*") if item.is_file()):
        relative = path.relative_to(stage)
        entries.append((sha256_file(path), relative))
    return entries


def build_stage(session: str, host_tools: Path, force: bool) -> dict[str, object]:
    selection = SESSION[session]
    output_root = stage_wp770.validate_output_root(Path(selection["output"]))
    source_stage = SOURCE_STAGE.resolve(strict=True)
    source_manifest = SOURCE_MANIFEST.resolve(strict=True)
    host_tools = host_tools.resolve(strict=True)
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-933 source manifest drifted")
    source_entries = stage_wp770.parse_manifest(source_manifest)
    if len(source_entries) != 369:
        raise ValueError("WP-933 source file count drifted")
    if sha256_file(source_stage / "USRDIR/EBOOT.BIN") != EBOOT_SHA256:
        raise ValueError("WP-933 repaired EBOOT drifted")
    if sha256_file(source_stage / "USRDIR/openmw/openmw.cfg") != CONFIG_SHA256:
        raise ValueError("WP-933 owner-cabin config drifted")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"output already exists: {output_root}")
    for path in (building, output_root if force else None):
        if path is not None and path.exists():
            stage_wp860._remove_output_tree(path)
    stage = building / "stage"
    stage.mkdir(parents=True)

    try:
        included_sentinels = set(selection["sentinels"])
        for expected_hash, relative in source_entries:
            if relative == Path("PARAM.SFO") or relative == AB_SENTINEL:
                continue
            if relative.suffix == ".enabled" and relative not in included_sentinels:
                continue
            source = source_stage / relative
            if sha256_file(source) != expected_hash:
                raise ValueError(f"WP-933 source file drifted: {relative}")
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        subprocess.run(
            [
                sys.executable,
                str(host_tools / "sfo.py"),
                "--title",
                str(selection["title"]),
                "--appid",
                "OMWP00010",
                "-f",
                str(selection["sfo"]),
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
            branding.append(
                {"path": name, "bytes": expected_bytes, "sha256": expected_hash}
            )

        enabled_sentinels = {
            path.relative_to(stage)
            for path in stage.rglob("*.enabled")
            if path.is_file()
        }
        if enabled_sentinels != included_sentinels:
            raise AssertionError(
                "hardware sentinel set drifted: "
                + ", ".join(str(path) for path in sorted(enabled_sentinels))
            )
        if AB_SENTINEL in enabled_sentinels:
            raise AssertionError("WP-903 suppression A/B must not ship to hardware")
        if any(
            path.suffix.casefold() in CONTENT_EXTENSIONS
            for path in stage.rglob("*")
            if path.is_file()
        ):
            raise AssertionError("hardware update contains game or mod content")
        if any(path.is_symlink() for path in stage.rglob("*")):
            raise AssertionError("hardware update stage contains a symlink")

        entries = manifest_for(stage)
        manifest_path = building / "PAYLOAD-SHA256SUMS"
        manifest_path.write_text(
            "".join(f"{digest}  ./{relative.as_posix()}\n" for digest, relative in entries),
            encoding="utf-8",
            newline="\n",
        )
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": selection["work_package"],
            "source_checkpoint": "36901a4",
            "source_work_package": "WP-933",
            "session": session,
            "automatic_session_mode": (
                "SinglePlayer" if session == "single-player" else "Tes3mp"
            ),
            "expected_scene": "Unknown Shipwreck, Cabin",
            "title": selection["title"],
            "title_id": "OMWP00010",
            "version": selection["version"],
            "stage": "stage",
            "stage_files": len(entries),
            "payload_manifest_sha256": sha256_file(manifest_path),
            "eboot_bytes": (stage / "USRDIR/EBOOT.BIN").stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "config_sha256": CONFIG_SHA256,
            "owned_content_tree_sha256": CONTENT_TREE_SHA256,
            "requires_installed_wp620_owner_content": True,
            "owned_content_included": False,
            "bethesda_game_data_included": False,
            "owner_provided_branding_assets_included": True,
            "owner_provided_branding_assets": branding,
            "distributable": False,
            "diagnostic_draw_or_shader_sentinel_present": False,
            "single_player_world_ab_sentinel_present": False,
            "enabled_sentinels": sorted(path.name for path in enabled_sentinels),
            "native_readback_enabled": True,
            "content_memory_telemetry_enabled": True,
            "automatic_input_profile": "DualShock3",
            "automatic_display_profile": "720p60",
            "automatic_presentation_filter": "OFF",
            "tes3mp_host": "192.168.7.5",
            "tes3mp_port": 25565,
            "hardware_test_target": True,
            "rpcs3_validation_required_before_packaging": True,
        }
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
    parser.add_argument("--session", choices=tuple(SESSION), required=True)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(args.session, args.host_tools, args.force)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
