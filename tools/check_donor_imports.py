#!/usr/bin/env python3
"""Reject tracked donor code/artifacts and enforce the WP-090 policy."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path, PurePosixPath


BLOCKED_PARTS = {"quake", "quake2", "q2ps3", "yquake2", "ref_rsx"}
BLOCKED_SUFFIXES = {".vcg", ".fcg", ".vpo", ".fpo", ".pak"}
ALLOWED_ROOTS = {
    PurePosixPath("reports/quake2-ps3"),
    PurePosixPath("reports/donors"),
}
ALLOWED_EXACT = {
    PurePosixPath("config/donor-policy.json"),
    PurePosixPath("platform/ps3/rsx/shaders/solid_color.fcg"),
    PurePosixPath("platform/ps3/rsx/shaders/solid_color.vcg"),
    PurePosixPath("platform/ps3/rsx/shaders/textured_lod.fcg"),
    PurePosixPath("platform/ps3/rsx/shaders/textured_lod.vcg"),
    # Independently authored OpenMW translations locked by WP-120. Keep this
    # explicit so arbitrary shader files cannot bypass the donor-artifact gate.
    PurePosixPath("platform/ps3/shader_pack/sources/fullscreen.vcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/fullscreen_copy.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ripple_blobber.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ripple_simulate.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/shadow_alpha.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/shadow_alpha.vcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ui_textured.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ui_textured.vcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/world_lit.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/world_lit.vcg"),
    PurePosixPath("tools/check_donor_imports.py"),
    PurePosixPath("tools/verify_donor_policy.py"),
}


def tracked_files(root: Path) -> list[PurePosixPath]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        stdout=subprocess.PIPE,
    )
    return [PurePosixPath(item.decode("utf-8")) for item in result.stdout.split(b"\0") if item]


def is_allowed(path: PurePosixPath) -> bool:
    if path in ALLOWED_EXACT:
        return True
    return any(root == path or root in path.parents for root in ALLOWED_ROOTS)


def main() -> int:
    parser = argparse.ArgumentParser()
    repository = Path(__file__).resolve().parents[1]
    parser.add_argument("--root", type=Path, default=repository)
    parser.add_argument("--policy", type=Path, default=repository / "config" / "donor-policy.json")
    args = parser.parse_args()

    policy = json.loads(args.policy.read_text(encoding="utf-8"))
    problems: list[str] = []
    if policy["policy"].get("literal_copy_allowed") is not False:
        problems.append("donor policy must keep literal_copy_allowed=false")
    for component in policy["components"]:
        if component["disposition"] == "attributed_copy":
            problems.append(f"attributed_copy is not authorized: {component['id']}")

    for relative in tracked_files(args.root.resolve()):
        if is_allowed(relative):
            continue
        folded_parts = {part.casefold() for part in relative.parts}
        suffix = relative.suffix.casefold()
        if folded_parts.intersection(BLOCKED_PARTS):
            problems.append(f"tracked donor-like path outside reports/policy: {relative}")
        if suffix in BLOCKED_SUFFIXES:
            problems.append(f"tracked donor shader/game artifact: {relative}")

    if problems:
        print("Donor import policy failed:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print("Donor import policy passed: no literal or attributed donor code is tracked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
