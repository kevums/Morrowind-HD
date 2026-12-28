#!/usr/bin/env python3
"""Compose the WP-860 cached-camera-path engine with Kevin-owned GOTY data for RPCS3."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import ps3_content_tool
import stage_minimal_content_rpcs3_wp770 as stage_wp770


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp860-v1.48-camera-path-cache-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp860-owned-goty-camera-path-cache-rpcs3"
)
DEFAULT_PROFILE = ROOT / "config" / "content-profile-goty-hardware-v1.json"
DEFAULT_REFERENCE_AUDIT = (
    ROOT / "reports" / "content" / "wp515-local-goty-content-audit.json"
)
EXPECTED_SOURCE_FILES = 353
EXPECTED_OWNED_SPLASH_FILES = 11
EXPECTED_FREE_STAGE_FILES = 367
EXPECTED_EBOOT_SHA256 = (
    "536e2c03fc6095ae0c18e5e77382c3890a452eab9780a07342255df29a7b34e0"
)
READBACK_SENTINEL_PATH = "USRDIR/openmw/wp800-native-world-readback.enabled"
READBACK_SENTINEL_DATA = b"OPENMW_PS3_WP800_NATIVE_WORLD_READBACK=1\n"
CONTENT_MEMORY_SENTINEL_PATH = "USRDIR/openmw/wp810-content-memory.enabled"
CONTENT_MEMORY_SENTINEL_DATA = b"OPENMW_PS3_WP810_CONTENT_MEMORY=1\n"
GAMEPLAY_PRESENTATION_SENTINEL_PATH = Path(
    "USRDIR/openmw/wp888-gameplay-motion.enabled"
)
GAMEPLAY_PRESENTATION_SENTINEL_DATA = b"OPENMW_PS3_WP888_GAMEPLAY_MOTION=1\n"
CONTENT_LINK = Path("USRDIR/userdata/openmw/owned-goty-v1/content")
GUEST_CONTENT_ROOT = "/app_home/userdata/openmw/owned-goty-v1/content"
LOW_MEMORY_DATA_ROOT = Path("USRDIR/ps3-lowmem")
GUEST_LOW_MEMORY_DATA_ROOT = "/app_home/ps3-lowmem"
START_CELL = "Unknown Shipwreck, Cabin"
START_CELL_REFERENCE_COUNT = 7
START_CELL_HAS_WATER = False
START_CELL_ACTOR_REFERENCE_COUNT = 0
CAMERA_SCRIPT = Path(
    "USRDIR/openmw/resources/vfs/scripts/omw/camera/camera.lua"
)
CAMERA_REQUIRE_SOURCE = "local camera = require('openmw.camera')"
AMBIENT_REQUIRE_UNATTENDED = "local ambient = require('openmw.ambient')"
VANITY_DELAY_SOURCE = "local vanityDelay = core.getGMST('fVanityDelay')"
VANITY_DELAY_UNATTENDED = (
    "local vanityDelay = math.huge -- PS3 unattended certification; manual POV remains enabled"
)
ON_FRAME_SOURCE = """local function onFrame(dt)
    if core.isWorldPaused() or I.UI.getMode() then return end
"""
CONFIG_MARKER = "# WP-860 owner-only GOTY cached-camera-path RPCS3 diagnostic."
CONFIG_SUFFIX = f"""

{CONFIG_MARKER}
# The data directory is linked from the pinned local owner copy and is never
# copied into Git or a distributable update package.
data=\"{GUEST_CONTENT_ROOT}\"
data=\"{GUEST_LOW_MEMORY_DATA_ROOT}\"
fallback-archive=Morrowind.bsa
fallback-archive=Tribunal.bsa
fallback-archive=Bloodmoon.bsa
content=Morrowind.esm
content=Tribunal.esm
content=Bloodmoon.esm
start={START_CELL}
skip-menu=true
new-game=false
no-sound=true
tes3mp-host=192.168.7.5
tes3mp-port=25565
tes3mp-player-name=OpenMW PS3 WP860
tes3mp-password=blankpassword
tes3mp-data-file=Morrowind.esm|7B6AF5B9
tes3mp-data-file=Tribunal.esm|F481F334
tes3mp-data-file=Bloodmoon.esm|43DD2132
"""
PS3_BOOT_FLOOR_SETTINGS = """[Camera]
viewing distance = 4096

[Cells]
preload enabled = false
preload num threads = 0
preload exterior grid = false
preload fast travel = false
preload doors = false
preload instances = false
preload cell cache min = 1
preload cell cache max = 1
preload cell expiry delay = 0
cache expiry delay = 0
target framerate = 30

[Terrain]
distant terrain = false
object paging = false
object paging active grid = false

[Map]
local map resolution = 128
local map widget size = 256
max local viewing distance = 1

[Sound]
buffer cache min = 1
buffer cache max = 4
hrtf enable = 0

[Navigator]
enable = false
max nav mesh tiles cache size = 4194304
max tiles number = 64
wait until min distance to player = 0
enable nav mesh disk cache = false
write to navmeshdb = false

[Shadows]
enable shadows = false
number of shadow maps = 1
shadow map resolution = 256
object shadows = false

[Physics]
async num threads = 0

[Lua]
lua num threads = 0
"""
PS3_LOW_MEMORY_SPLASH_TGA = bytes(
    (
        0, 0, 2,  # no ID, no color map, uncompressed true-color image
        0, 0, 0, 0, 0,  # color-map specification
        0, 0, 0, 0,  # x/y origin
        1, 0, 1, 0,  # one pixel wide and high
        24, 0,  # 24-bit BGR, bottom-left origin
        16, 16, 16,  # dark neutral pixel
        0, 0, 0, 0,  # no TGA 2.0 extension area
        0, 0, 0, 0,  # no TGA 2.0 developer area
    )
) + b"TRUEVISION-XFILE.\0"


def _is_directory_link(path: Path) -> bool:
    return path.is_symlink() or (
        hasattr(path, "is_junction") and path.is_junction()
    )


def _unlink_directory_link(path: Path) -> None:
    if not _is_directory_link(path):
        return
    if os.name == "nt" and hasattr(path, "is_junction") and path.is_junction():
        os.rmdir(path)
    else:
        path.unlink()


def _remove_output_tree(path: Path) -> None:
    link = path / "stage" / CONTENT_LINK
    if _is_directory_link(link):
        _unlink_directory_link(link)
    if path.exists():
        shutil.rmtree(path)


def create_directory_link(source: Path, destination: Path) -> None:
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError(f"owned GOTY data directory is missing: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or _is_directory_link(destination):
        raise ValueError(f"content-link destination already exists: {destination}")
    if os.name == "nt":
        completed = subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(destination), str(source)],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            raise OSError(
                "could not create owned-content junction: "
                + (completed.stderr or completed.stdout).strip()
            )
    else:
        destination.symlink_to(source, target_is_directory=True)
    if not _is_directory_link(destination) or not destination.is_dir():
        raise OSError(f"owned-content link was not created: {destination}")


def verify_owned_content(
    data_root: Path, profile_path: Path, reference_audit_path: Path
) -> dict[str, object]:
    profile, _ = ps3_content_tool.load_profile(profile_path)
    goty_components = [
        component for component in profile["components"] if component["id"] == "goty"
    ]
    if len(goty_components) != 1:
        raise ValueError("WP-805 profile must contain exactly one GOTY component")
    scan = ps3_content_tool.scan_component(goty_components[0], data_root)
    actual = ps3_content_tool.public_component_record(goty_components[0], scan)
    reference = json.loads(reference_audit_path.read_text(encoding="utf-8"))
    expected_matches = [
        component
        for component in reference["components"]
        if component.get("id") == "goty"
    ]
    if len(expected_matches) != 1:
        raise ValueError("reference audit must contain exactly one GOTY component")
    expected = expected_matches[0]
    for field in ("files", "bytes", "tree_sha256", "required_goty_files"):
        if actual.get(field) != expected.get(field):
            raise ValueError(f"owned GOTY differs from the pinned audit: {field}")
    return {
        "files": actual["files"],
        "bytes": actual["bytes"],
        "tree_sha256": actual["tree_sha256"],
        "required_goty_files": actual["required_goty_files"],
    }


def create_low_memory_splash_overrides(data_root: Path, stage: Path) -> list[str]:
    source = data_root / "Splash"
    splash_files = sorted(path for path in source.rglob("*") if path.is_file())
    if len(splash_files) != EXPECTED_OWNED_SPLASH_FILES:
        raise ValueError(
            "owned GOTY splash inventory differs from the pinned profile: "
            f"{len(splash_files)}"
        )
    names: list[str] = []
    for splash in splash_files:
        relative = splash.relative_to(data_root)
        if splash.suffix.casefold() != ".tga":
            raise ValueError(f"unsupported owned splash override: {relative.as_posix()}")
        destination = stage / LOW_MEMORY_DATA_ROOT / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(PS3_LOW_MEMORY_SPLASH_TGA)
        names.append(relative.as_posix())
    return names


def configure_owned_content(
    config: Path,
    config_suffix: str = CONFIG_SUFFIX,
    config_marker: str = CONFIG_MARKER,
) -> None:
    text = config.read_text(encoding="utf-8")
    if config_marker in text:
        raise ValueError("source config already contains the WP-805 block")
    base = text.rstrip("\r\n")
    configured = base + config_suffix
    if "OpenMWPS3Smoke.omwgame" in configured or 'data="/app_home/smoke"' in configured:
        raise AssertionError("synthetic WP-800 content remained in WP-805 config")
    config.write_text(configured, encoding="utf-8", newline="\n")


def configure_unattended_camera(
    stage: Path,
    force_third_person_after_seconds: float | None = None,
    third_person_music_suspend_before_seconds: float = 0,
    third_person_music_suspend_after_seconds: float = 0,
    force_player_movement_after_seconds: float | None = None,
    force_player_movement_duration_seconds: float = 0,
) -> None:
    camera_script = stage / CAMERA_SCRIPT
    text = camera_script.read_text(encoding="utf-8")
    if text.count(VANITY_DELAY_SOURCE) != 1:
        raise ValueError("unexpected OpenMW camera vanity-delay source")
    text = text.replace(VANITY_DELAY_SOURCE, VANITY_DELAY_UNATTENDED)
    if force_third_person_after_seconds is not None:
        if force_third_person_after_seconds <= 0:
            raise ValueError("third-person automation delay must be positive")
        if (
            third_person_music_suspend_before_seconds < 0
            or third_person_music_suspend_after_seconds < 0
        ):
            raise ValueError("third-person music suspension windows must be non-negative")
        if third_person_music_suspend_before_seconds >= force_third_person_after_seconds:
            raise ValueError("third-person music suspension must start after gameplay begins")
        if force_player_movement_after_seconds is not None:
            if force_player_movement_after_seconds <= force_third_person_after_seconds:
                raise ValueError(
                    "gameplay movement must start after the third-person transition"
                )
            if force_player_movement_duration_seconds <= 0:
                raise ValueError("gameplay movement duration must be positive")
        if text.count(ON_FRAME_SOURCE) != 1:
            raise ValueError("unexpected OpenMW camera onFrame source")
        delay = format(force_third_person_after_seconds, ".9g")
        suspend_music = (
            third_person_music_suspend_before_seconds > 0
            or third_person_music_suspend_after_seconds > 0
        )
        if suspend_music:
            if text.count(CAMERA_REQUIRE_SOURCE) != 1:
                raise ValueError("unexpected OpenMW camera module import")
            text = text.replace(
                CAMERA_REQUIRE_SOURCE,
                CAMERA_REQUIRE_SOURCE + "\n" + AMBIENT_REQUIRE_UNATTENDED,
            )
            suspend_start = format(
                force_third_person_after_seconds
                - third_person_music_suspend_before_seconds,
                ".9g",
            )
            suspend_end = format(
                force_third_person_after_seconds
                + third_person_music_suspend_after_seconds,
                ".9g",
            )
            music_variables = f"""local ps3ThirdPersonMusicSuspendStart = {suspend_start}
local ps3ThirdPersonMusicSuspendEnd = {suspend_end}
local ps3ThirdPersonMusicSuspendReported = false
"""
            music_update = """    if ps3ThirdPersonTimer >= ps3ThirdPersonMusicSuspendStart
        and ps3ThirdPersonTimer < ps3ThirdPersonMusicSuspendEnd then
        ambient.stopMusic()
        if not ps3ThirdPersonMusicSuspendReported then
            ps3ThirdPersonMusicSuspendReported = true
            print('OPENMW_PS3_CAMERA_AUTOMATION schema=1 stage=music_suspended')
        end
    end
"""
        else:
            music_variables = ""
            music_update = ""
        if force_player_movement_after_seconds is not None:
            movement_delay = format(force_player_movement_after_seconds, ".9g")
            movement_duration = format(force_player_movement_duration_seconds, ".9g")
            movement_variables = f"""local ps3GameplayMovementDelay = {movement_delay}
local ps3GameplayMovementDuration = {movement_duration}
local ps3GameplayMovementStarted = false
local ps3GameplayMovementCompleted = false
local ps3GameplayMovementStartPosition = nil
local ps3GameplayMovementMaxDistance = 0
"""
            movement_update = """    if not ps3GameplayMovementCompleted
        and ps3ThirdPersonTimer >= ps3GameplayMovementDelay then
        if not ps3GameplayMovementStarted then
            ps3GameplayMovementStarted = true
            ps3GameplayMovementStartPosition = self.position
            print(string.format(
                'OPENMW_PS3_GAMEPLAY_MOTION schema=1 stage=begin source=lua_controls x=%.6f y=%.6f z=%.6f',
                self.position.x, self.position.y, self.position.z))
        end
        if ps3ThirdPersonTimer
            < ps3GameplayMovementDelay + ps3GameplayMovementDuration then
            self.controls.jump = false
            self.controls.run = true
            self.controls.movement = 1
            self.controls.sideMovement = 0
            self.controls.yawChange = 0
            local distance = (self.position - ps3GameplayMovementStartPosition):length()
            ps3GameplayMovementMaxDistance = math.max(
                ps3GameplayMovementMaxDistance, distance)
        else
            self.controls.jump = false
            self.controls.run = false
            self.controls.movement = 0
            self.controls.sideMovement = 0
            self.controls.yawChange = 0
            local displacement
                = (self.position - ps3GameplayMovementStartPosition):length()
            ps3GameplayMovementCompleted = true
            print(string.format(
                'OPENMW_PS3_GAMEPLAY_MOTION schema=1 stage=complete source=lua_controls x=%.6f y=%.6f z=%.6f displacement=%.6f max_distance=%.6f',
                self.position.x, self.position.y, self.position.z,
                displacement, ps3GameplayMovementMaxDistance))
        end
    end
"""
        else:
            movement_variables = ""
            movement_update = ""
        automation = f"""local ps3ThirdPersonDelay = {delay}
local ps3ThirdPersonTimer = 0
local ps3ThirdPersonTriggered = false
{music_variables}
{movement_variables}

local function onFrame(dt)
    if core.isWorldPaused() or I.UI.getMode() then return end
    ps3ThirdPersonTimer = ps3ThirdPersonTimer + dt
{music_update}
    if not ps3ThirdPersonTriggered then
        if ps3ThirdPersonTimer >= ps3ThirdPersonDelay then
            third_person.standingPreview = false
            primaryMode = MODE.ThirdPerson
            camera.setMode(primaryMode)
            ps3ThirdPersonTriggered = true
            print('OPENMW_PS3_CAMERA_AUTOMATION schema=1 stage=triggered mode=third_person')
        end
    end
{movement_update}
"""
        text = text.replace(ON_FRAME_SOURCE, automation)
    elif force_player_movement_after_seconds is not None:
        raise ValueError("gameplay movement requires a third-person transition")
    camera_script.write_text(text, encoding="utf-8", newline="\n")


def build_stage(
    source_stage: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
    *,
    config_suffix: str = CONFIG_SUFFIX,
    config_marker: str = CONFIG_MARKER,
    settings_profile: str = PS3_BOOT_FLOOR_SETTINGS,
    work_package: str = "WP-860",
    purpose: str = "owner-only GOTY cached camera tracking path certification in RPCS3",
    source_work_package: str = "WP-860 cached-camera-path free runtime",
    expected_eboot_sha256: str = EXPECTED_EBOOT_SHA256,
    sound_enabled: bool = False,
    sound_disable_scope: str | None = "WP-860 memory-headroom diagnostic only",
    disable_idle_vanity: bool = False,
    force_third_person_after_seconds: float | None = None,
    third_person_music_suspend_before_seconds: float = 0,
    third_person_music_suspend_after_seconds: float = 0,
    force_player_movement_after_seconds: float | None = None,
    force_player_movement_duration_seconds: float = 0,
    additional_sentinel_files: dict[Path, bytes] | None = None,
    result_metadata: dict[str, object] | None = None,
    expected_source_files: int = EXPECTED_SOURCE_FILES,
    expected_free_stage_files: int = EXPECTED_FREE_STAGE_FILES,
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    source_manifest = source_stage.parent / "PAYLOAD-SHA256SUMS"
    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != expected_source_files:
        raise ValueError(
            f"WP-860 source manifest must contain {expected_source_files} files: "
            f"{len(entries)}"
        )
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file():
            raise ValueError(f"WP-860 source file is missing: {relative.as_posix()}")
        if stage_wp770.sha256_file(source) != expected_hash:
            raise ValueError(f"WP-860 source hash mismatch: {relative.as_posix()}")
    if stage_wp770.sha256_file(source_stage / "USRDIR/EBOOT.BIN") != expected_eboot_sha256:
        raise ValueError("WP-860 requires the exact cached-camera-path EBOOT")

    owned = verify_owned_content(data_root, profile_path, reference_audit_path)
    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (output_root, building):
        if candidate.exists():
            if not force:
                raise ValueError(f"output already exists (use --force): {candidate}")
            _remove_output_tree(candidate)

    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for _, relative in entries:
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        configure_owned_content(
            stage / "USRDIR/openmw/openmw.cfg", config_suffix, config_marker
        )
        settings = stage / "USRDIR/config/openmw/settings.cfg"
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(
            settings_profile, encoding="utf-8", newline="\n"
        )
        if (
            disable_idle_vanity
            or force_third_person_after_seconds is not None
            or force_player_movement_after_seconds is not None
        ):
            configure_unattended_camera(
                stage,
                force_third_person_after_seconds,
                third_person_music_suspend_before_seconds,
                third_person_music_suspend_after_seconds,
                force_player_movement_after_seconds,
                force_player_movement_duration_seconds,
            )
        sentinel = stage / READBACK_SENTINEL_PATH
        sentinel.write_bytes(READBACK_SENTINEL_DATA)
        content_memory_sentinel = stage / CONTENT_MEMORY_SENTINEL_PATH
        content_memory_sentinel.write_bytes(CONTENT_MEMORY_SENTINEL_DATA)
        extra_sentinels = additional_sentinel_files or {}
        for relative, data in extra_sentinels.items():
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"unsafe additional sentinel path: {relative}")
            destination = stage / relative
            if destination.exists():
                raise ValueError(f"additional sentinel already exists: {relative}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        splash_overrides = create_low_memory_splash_overrides(data_root, stage)
        if stage_wp770.sha256_file(stage / "USRDIR/EBOOT.BIN") != expected_eboot_sha256:
            raise AssertionError("staged EBOOT hash drifted")

        free_files = sum(1 for path in stage.rglob("*") if path.is_file())
        expected_free_files = expected_free_stage_files + len(extra_sentinels)
        if free_files != expected_free_files:
            raise AssertionError(f"unexpected free-stage file count: {free_files}")
        stage_wp770.write_payload_manifest(stage, building / "PAYLOAD-SHA256SUMS")
        create_directory_link(data_root, stage / CONTENT_LINK)

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": work_package,
            "purpose": purpose,
            "source_work_package": source_work_package,
            "source_manifest_files": len(entries),
            "free_stage_files": free_files,
            "eboot_bytes": (stage / "USRDIR/EBOOT.BIN").stat().st_size,
            "eboot_sha256": expected_eboot_sha256,
            "owned_content": owned,
            "owned_content_link": CONTENT_LINK.as_posix(),
            "owned_content_guest_root": GUEST_CONTENT_ROOT,
            "owned_content_linked_not_copied": True,
            "owned_source_paths_included": False,
            "fallback_archives": [
                "Morrowind.bsa",
                "Tribunal.bsa",
                "Bloodmoon.bsa",
            ],
            "content_order": [
                "Morrowind.esm",
                "Tribunal.esm",
                "Bloodmoon.esm",
            ],
            "start_cell": START_CELL,
            "start_cell_reference_count": START_CELL_REFERENCE_COUNT,
            "start_cell_has_water": START_CELL_HAS_WATER,
            "start_cell_actor_reference_count": START_CELL_ACTOR_REFERENCE_COUNT,
            "settings_profile": "ps3_boot_floor",
            "settings_sha256": stage_wp770.sha256_file(settings),
            "sound_enabled": sound_enabled,
            "loading_splash_override_root": GUEST_LOW_MEMORY_DATA_ROOT,
            "loading_splash_override_files": splash_overrides,
            "loading_splash_override_bytes_each": len(PS3_LOW_MEMORY_SPLASH_TGA),
            "skip_menu": True,
            "new_game_sequence": False,
            "synthetic_smoke_fixture_present": False,
            "native_world_readback_enabled": True,
            "content_memory_telemetry_enabled": True,
            "additional_sentinel_files": [
                path.as_posix() for path in sorted(extra_sentinels)
            ],
            "streaming_global_reference_lookup_enabled": True,
            "compact_static_id_index_enabled": True,
            "compact_reference_count_index_enabled": True,
            "early_tiled_readback_reservation_enabled": True,
            "post_capture_readback_release_enabled": True,
            "frame_bad_alloc_stage_diagnostic_enabled": True,
            "world_bad_alloc_stage_diagnostic_enabled": True,
            "rendering_bad_alloc_stage_diagnostic_enabled": True,
            "camera_bad_alloc_stage_diagnostic_enabled": True,
            "camera_tracking_path_cache_enabled": True,
            "osg_warning_allocation_suppression_enabled": True,
            "osg_legacy_gl_error_polling_disabled": True,
            "owner_only": True,
            "contains_bethesda_content": True,
            "rpcs3_only": True,
            "hardware_test_target": False,
            "distributable": False,
        }
        if sound_disable_scope is not None:
            result["sound_disable_scope"] = sound_disable_scope
        if result_metadata is not None:
            overlap = result.keys() & result_metadata.keys()
            if overlap:
                raise ValueError(f"result metadata overrides reserved fields: {sorted(overlap)}")
            result.update(result_metadata)
        (building / "STAGE-VERIFICATION.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(building, output_root)
        return result
    except BaseException:
        _remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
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
