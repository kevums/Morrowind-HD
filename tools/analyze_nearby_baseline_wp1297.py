#!/usr/bin/env python3
"""Audit the nearby runtime fixture; do not equate boot or setup with visual correctness."""

import argparse
import configparser
import hashlib
import json
import re
from pathlib import Path

EBOOT = "8b5292296f4b84402fae3d20289d4cc6700602e789072c207de410a186b3ea26"
MASTERS = ["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"]
ARCHIVES = [name.replace(".esm", ".bsa") for name in MASTERS]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_logs(tty, rpcs3):
    faults = [line for line in (tty + "\n" + rpcs3).splitlines() if re.search(
        r"bad_alloc|CELL_ENOMEM|Fatal error:|Error loading|Segmentation fault|"
        r"Access violation|Emulation has been frozen|PPU Trap!|JIT: Out of memory", line, re.I)]
    memory = [int(value) for value in re.findall(r"(?:^| )available=(\d+)", tty, re.M)]
    exterior = [float(value) for value in re.findall(
        r"OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 [^\r\n]*?elapsed=([0-9.]+) "
        r"[^\r\n]*?cell_type=exterior [^\r\n]*?grid_x=16 grid_y=4 ", tty)]
    paging = [line for line in tty.splitlines() if re.search(
        r"OPENMW_PS3_WP1196_(?:BOUNDED_OBJECT_PAGING|OBJECT_CHUNK)\b", line)]
    checks = {
        "emulator_log_present": bool(rpcs3.strip()),
        "no_runtime_faults": not faults,
        "memory_floor_12mib": bool(memory) and min(memory) >= 12 * 1024 * 1024,
        "all_master_loads_in_order": re.findall(r"Loading content file (\w+\.esm)\b", tty) == MASTERS,
        "all_archives_opened_in_order": re.findall(r"Adding BSA archive [^\r\n]*/(\w+\.bsa)\b", tty) == ARCHIVES,
        "mono_720p_boot": bool(re.search(r"OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 [^\r\n]* "
                                        r"display_profile=0 stereo_depth=10 [^\r\n]*graphics_quality=1\b", tty)),
        "mono_viewport": bool(re.search(r"OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT schema=2 [^\r\n]* view=1280x720 "
                                        r"viewport=0,0,1280,720 ", tty)),
        "no_object_paging_activity": not paging,
        "exterior_updates_continue": len(exterior) >= 2 and exterior[-1] - exterior[0] >= 5,
    }
    return {"checks": checks, "faults": faults, "paging_markers": paging,
            "memory_sample_count": len(memory), "minimum_available_bytes": min(memory) if memory else None,
            "exterior_update_samples": len(exterior),
            "exterior_observed_span_seconds": exterior[-1] - exterior[0] if exterior else 0}


def inspect_census(tty):
    passes = []
    for line in tty.splitlines():
        if re.match(r"OPENMW_PS3_WP1298_RENDER_PASS schema=[12] ", line):
            passes.append(dict(re.findall(r"(\w+)=([^ ]+)", line)))
    captures = [dict(re.findall(r"(\w+)=([^ ]+)", line)) for line in tty.splitlines()
                if line.startswith("OPENMW_PS3_WP1298_NEARBY_READBACK schema=1 ")]
    def consistent(row):
        try:
            return (int(row["submitted"]) == sum(int(row[key]) for key in
                    ("terrain_base", "terrain_blend", "water", "sky", "other"))
                    and int(row["emitted"]) == int(row["submitted"]) + int(row["skipped"]))
        except (KeyError, ValueError):
            return False
    def number(row, key):
        try:
            return float(row.get(key, "nan"))
        except ValueError:
            return float("nan")
    def main_camera(row):
        if row.get("perspective") != "1":
            return False
        if row.get("schema") == "2":
            return row.get("main_scene") == "1" and row.get("camera_name") == "SceneCam"
        # Preserve the original WP1298 rule when inspecting its failed schema-1 evidence.
        return row.get("schema") == "1" and row.get("target") == "3"
    checks = {
        "render_pass_census_present_and_bounded": 1 <= len(passes) <= 96,
        "census_sample_sequence_complete": bool(passes)
            and [row.get("sample") for row in passes] == [str(i) for i in range(1, len(passes) + 1)],
        "submission_categories_reconcile": bool(passes) and all(consistent(row) for row in passes),
        "census_finish_succeeded": bool(passes) and all(row.get("finish_ok") == "1" for row in passes),
        "exterior_capture_after_main_terrain": len(captures) == 1 and captures[0].get("captured") == "1"
            and number(captures[0], "main_terrain_frames") >= 8
            and any(row.get("frame") == captures[0].get("frame") and main_camera(row)
                    and row.get("active") == "1"
                    and number(row, "terrain_base") + number(row, "terrain_blend") > 0 for row in passes),
        "main_camera_far_plane_matches_short_distance": any(main_camera(row)
            and abs(number(row, "far") - 4096) <= 1 for row in passes),
    }
    return {"checks": checks, "passes": passes, "captures": captures}


def inspect_late_readback(evidence):
    ppm = evidence / "openmw_ps3_wp1298_nearby_frame.ppm"
    marker = evidence / "openmw_ps3_wp1298_nearby_readback.txt"
    complete_image = False
    if ppm.is_file():
        try:
            magic, dimensions, maximum, pixels = ppm.read_bytes().split(b"\n", 3)
            width, height = map(int, dimensions.split())
            complete_image = magic == b"P6" and maximum == b"255" and (width, height) == (1280, 720)
            complete_image = complete_image and len(pixels) == width * height * 3
        except ValueError:
            pass
    marker_text = marker.read_text(encoding="utf-8", errors="replace") if marker.is_file() else ""
    fields = dict(re.findall(r"(\w+)=([^ \r\n]+)", marker_text))
    return {"checks": {
        "late_frame_pixels_complete_720p": complete_image,
        "late_frame_capture_marker_succeeded": marker_text.startswith("OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 ")
            and all(fields.get(key) == value for key, value in {
                "status": "captured", "width": "1280", "height": "720", "image_written": "1", "passed": "1"
            }.items()),
    }, "ppm_sha256": sha(ppm) if ppm.is_file() else None,
       "marker_sha256": sha(marker) if marker.is_file() else None}


def analyze(stage_root, evidence, base_exit, *, expected_eboot=EBOOT,
            expected_work_package="WP-1297-NEARBY-FOG-BASELINE", census=False):
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    inherited_path = evidence / "result.json"
    inherited = json.loads(inherited_path.read_text(encoding="utf-8"))
    record_path = evidence / "wp1297-record-audit.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    tty_path, rpc_path = evidence / "TTY.log", evidence / "RPCS3.log"
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    result = inspect_logs(tty,
                          rpc_path.read_text(encoding="utf-8", errors="replace") if rpc_path.exists() else "")
    settings_path = stage_root / "stage/USRDIR/config/openmw/settings.cfg"
    settings = configparser.ConfigParser(interpolation=None)
    settings.read(settings_path, encoding="utf-8")
    cfg_path = stage_root / "stage/USRDIR/openmw/openmw.cfg"
    cfg = cfg_path.read_text(encoding="utf-8")
    result["checks"].update({
        "nearby_fixture_identity": stage.get("work_package") == expected_work_package
                                   and stage.get("nearby_baseline_fixture") is True,
        "exact_image": inherited.get("eboot_sha256") == expected_eboot
                       and sha(stage_root / "stage/USRDIR/EBOOT.BIN") == expected_eboot,
        "settings_identity": sha(settings_path) == stage.get("settings_sha256"),
        "short_view_distance": settings.getfloat("Camera", "viewing distance") == 4096,
        "distant_terrain_disabled": not settings.getboolean("Terrain", "distant terrain"),
        "object_paging_disabled": not settings.getboolean("Terrain", "object paging"),
        "groundcover_disabled": not settings.getboolean("Groundcover", "enabled"),
        "standard_linear_fog_configured": not settings.getboolean("Fog", "use distant fog")
                                          and not settings.getboolean("Fog", "radial fog")
                                          and not settings.getboolean("Fog", "exponential fog"),
        "full_goty_config_identity": sha(cfg_path) == stage.get("config_sha256")
                                     and re.findall(r"^content=(.+)$", cfg, re.M) == MASTERS
                                     and re.findall(r"^fallback-archive=(.+)$", cfg, re.M) == ARCHIVES,
        "pregame_record_restored": record.get("restored") is True
                                   and record.get("original_sha256") == record.get("restored_sha256"),
        "requested_record_written": record.get("display", {}).get("profile_code") == 0
                                    and record.get("quality", {}).get("quality_code") == 1,
        "inherited_nearby_runtime_passed": base_exit == 0 and inherited.get("passed") is True,
        "world_ready_before_input": inherited.get("exterior_helper_native_world_ready") is True,
        "native_world_submitted": inherited.get("native_world_active_observed") is True,
        "water_resources_prepared": inherited.get("compact_water_grid_observed") is True
                                    and inherited.get("shared_water_frames_observed") is True,
        "controller_ui_prepared": inherited.get("ps3_controller_ui_observed") is True,
        "frame_readback_present": (evidence / "openmw_ps3_wp800_native_world_frame.ppm").is_file(),
    })
    if census:
        result["render_census"] = inspect_census(tty)
        result["checks"].update(result["render_census"]["checks"])
        result["late_readback"] = inspect_late_readback(evidence)
        result["checks"].update(result["late_readback"]["checks"])
    result.update({
        "schema_version": 2, "work_package": expected_work_package + "-RPCS3",
        "stage": str(stage_root), "evidence": str(evidence), "eboot_sha256": expected_eboot,
        "stage_result_sha256": sha(stage_root / "result.json"),
        "inherited_result_sha256": sha(inherited_path), "record_audit_sha256": sha(record_path),
        "tty_sha256": sha(tty_path), "rpcs3_log_sha256": sha(rpc_path) if rpc_path.exists() else None,
        "base_runner_exit_code": base_exit, "passed": all(result["checks"].values()),
        "all_nearby_render_categories_validated": False, "frame_cost_validated": False,
        "fog_visual_and_culling_cost_validated": False,
        "full_expansion_gameplay_validated": False, "production_baseline_promoted": False,
        "physical_ps3_evidence": False, "hardware_fps_claim": False,
        "scope": "Full-GOTY cabin-to-coast runtime smoke check in mono 720p. Setup markers are not visual proof. "
                 "A direct image review and per-frame submission census remain required; no FPS or stereo claim.",
    })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--base-exit-code", type=int, required=True)
    parser.add_argument("--expected-eboot", default=EBOOT)
    parser.add_argument("--expected-work-package", default="WP-1297-NEARBY-FOG-BASELINE")
    parser.add_argument("--output-name", default="wp1297-nearby-result.json")
    parser.add_argument("--census", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"wp\d+-[a-z0-9-]+\.json", args.output_name):
        parser.error("Invalid analysis output basename")
    if not re.fullmatch(r"[0-9a-f]{64}", args.expected_eboot):
        parser.error("Expected EBOOT must be a lowercase SHA-256")
    output = args.evidence / args.output_name
    if output.exists():
        raise FileExistsError("Refusing to overwrite existing nearby analysis")
    result = analyze(args.stage.resolve(), args.evidence.resolve(), args.base_exit_code,
                     expected_eboot=args.expected_eboot, expected_work_package=args.expected_work_package,
                     census=args.census)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": result["checks"], "passed": result["passed"],
                      "minimum_available_bytes": result["minimum_available_bytes"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
