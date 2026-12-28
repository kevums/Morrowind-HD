#!/usr/bin/env python3
"""Independently verify the accepted WP1142 save and native-menu Load runs."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "reports/runtime/wp1142-base-morrowind-save-fixture-rpcs3-0002"
LOAD = ROOT / "reports/runtime/wp1142-base-morrowind-native-menu-load-rpcs3-0002"
WP1141_EBOOT_SHA256 = (
    "e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(fixture_dir: Path = FIXTURE, load_dir: Path = LOAD) -> dict[str, object]:
    fixture_dir = fixture_dir.resolve(strict=True)
    load_dir = load_dir.resolve(strict=True)
    fixture = load_json(fixture_dir / "result.json")
    load = load_json(load_dir / "result.json")
    frame = load_json(load_dir / "native-world-frame-verification.json")
    fixture_tty = (fixture_dir / "TTY.log").read_text(
        encoding="utf-8", errors="replace"
    )
    load_tty = (load_dir / "TTY.log").read_text(
        encoding="utf-8", errors="replace"
    )
    save = fixture_dir / "Autosave.omwsave"
    fixture_save_hash = sha256_file(save)

    checks = {
        "fixture_gate_passed": fixture["wp1142_fixture_gate_passed"] is True,
        "fixture_single_save_sequence": (
            fixture_tty.count(
                "OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=requested"
            )
            == 1
            and fixture_tty.count(
                "OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=complete"
            )
            == 1
            and "Writing saved game 'Autosave' for character 'player'"
            in fixture_tty
        ),
        "fixture_save_nonempty_and_hash_matched": (
            save.stat().st_size == fixture["wp1142_fixture_save_bytes"]
            and save.stat().st_size >= 1024
            and fixture_save_hash == fixture["wp1142_fixture_save_sha256"]
        ),
        "same_current_eboot_both_phases": (
            fixture["eboot_sha256"] == WP1141_EBOOT_SHA256
            and load["eboot_sha256"] == WP1141_EBOOT_SHA256
            and fixture["wp1142_fixture_same_eboot_as_wp1141"] is True
            and load["wp1142_load_same_eboot_as_wp1141"] is True
        ),
        "base_morrowind_without_tes3mp_layer": (
            fixture["wp1142_fixture_base_morrowind_only"] is True
            and load["wp1142_load_base_morrowind_only"] is True
            and fixture["expected_session_mode"] == "SinglePlayer"
            and load["expected_session_mode"] == "SinglePlayer"
        ),
        "native_menu_and_selector_boundary": (
            load["wp1142_load_native_boot_count"] == 1
            and load["wp1142_load_headless_game_shell_count"] == 1
            and load["wp1142_load_legacy_selector_count"] == 0
            and load["wp1142_load_new_game_start_count"] == 0
        ),
        "load_selected_exact_save_once": (
            load["wp1142_load_read_save_count"] == 1
            and load["wp1142_load_saved_game_count"] == 1
            and load_tty.count("Reading save file Autosave.omwsave") == 1
            and load_tty.count(
                "Loading saved game 'Autosave' for character 'player'"
            )
            == 1
        ),
        "fixture_cell_reconstructed": (
            load["wp1142_load_expected_fixture_cell"]
            == "Unknown Shipwreck, Cabin"
            and load["wp1142_load_fixture_cell_count"] == 1
            and "Loading cell Unknown Shipwreck, Cabin" in load_tty
        ),
        "post_load_exterior_transition_observed": (
            "Unloading cell Unknown Shipwreck, Cabin" in load_tty
            and "Loading cell Azura's Coast Region (16, 4)" in load_tty
            and load["wp1142_load_settled_exterior_visual_observed"] is True
        ),
        "native_world_submission_positive": (
            load["wp1142_load_world_marker_observed"] is True
            and load["wp1142_load_world_draws"] > 0
            and load["wp1142_load_geometry_uploads"] > 0
        ),
        "early_readback_bounded_not_overclaimed": (
            frame["valid"] is True
            and frame["passed"] is True
            and frame["world_region_nonblack_pixels"] > 0
            and load["wp1142_load_readback_phase"]
            == "first_loaded_frame_pre_settle"
            and load["wp1142_load_readback_world_geometry_claimed"] is False
        ),
        "no_nonrecoverable_fatal": (
            fixture["fatal_lines"] == 0
            and load["wp1142_load_nonrecoverable_fatal_count"] == 0
        ),
        "physical_boundary_preserved": (
            fixture["physical_ps3_evidence"] is False
            and load["physical_ps3_evidence"] is False
            and load["wp1142_load_physical_ps3_claimed"] is False
        ),
        "load_gate_passed": load["wp1142_load_gate_passed"] is True,
    }
    return {
        "schema_version": 1,
        "work_package": "WP-1142",
        "checks": checks,
        "passed_checks": sum(checks.values()),
        "total_checks": len(checks),
        "passed": all(checks.values()),
        "fixture_save_sha256": fixture_save_hash,
        "eboot_sha256": WP1141_EBOOT_SHA256,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    parser.add_argument("--load", type=Path, default=LOAD)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.fixture, args.load)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
