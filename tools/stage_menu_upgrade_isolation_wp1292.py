#!/usr/bin/env python3
"""Build the WP1292 hardware update stage without copying owner content."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as common
from patch_menu_upgrade_isolation_wp1292 import LEGACY_ROUTE_NAMES

ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1291-main-menu-log-isolation-save-safe"
NATIVE_ROOT = ROOT / "artifacts/diagnostics/wp1292-menu-upgrade-isolation-nativepack-v1"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1292-menu-upgrade-isolation-save-safe"
BASE_MANIFEST_SHA256 = "ad1f2cdaff63df424c20f9b39b25a03bc18e2254c9b47e4e2c32fccbc45cf24e"
BASE_EBOOT_SHA256 = "ddd2b17b416a74a1ef47ac7db05db430e20e05589e8f957ef72cfd4456f573d6"
LINKED_SHA256 = "c05f5d1a4c87de98de27dab46ab21c8841decdd2b8dc29f89c9480a489ac99e3"
EBOOT_SHA256 = "ffb40b48da286ea4f747df4b785e936929cf8cf6b71cc83fe14700116f064072"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists():
        raise FileExistsError(output)
    for path, expected in (
        (BASE_ROOT / "PAYLOAD-SHA256SUMS", BASE_MANIFEST_SHA256),
        (BASE_ROOT / "stage/USRDIR/EBOOT.BIN", BASE_EBOOT_SHA256),
        (NATIVE_ROOT / "openmw-wp1292-linked.elf", LINKED_SHA256),
        (NATIVE_ROOT / "EBOOT.BIN", EBOOT_SHA256),
    ):
        if common.sha256_file(path) != expected:
            raise ValueError(f"stage input identity drift: {path}")
    for line in (BASE_ROOT / "PAYLOAD-SHA256SUMS").read_text().splitlines():
        digest, relative = line.split("  ", 1)
        if common.sha256_file(BASE_ROOT / "stage" / relative) != digest:
            raise ValueError(f"base payload drift: {relative}")
    for p in BASE_ROOT.rglob("*"):
        if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
            raise ValueError(f"refusing to copy linked owner content: {p}")
    shutil.copytree(BASE_ROOT, output)
    stage = output / "stage"
    shutil.copy2(NATIVE_ROOT / "EBOOT.BIN", stage / "USRDIR/EBOOT.BIN")
    (stage / "USRDIR/openmw/wp1291-main-menu-log-isolation.enabled").unlink()
    sentinel = stage / "USRDIR/openmw/wp1292-menu-upgrade-isolation.enabled"
    sentinel.write_text("work-package=WP-1292\nlegacy-chargen-probes=isolated\n", encoding="ascii")
    for name in LEGACY_ROUTE_NAMES:
        if (stage / "USRDIR/openmw" / name).exists():
            raise ValueError(f"hardware stage contains legacy trigger: {name}")
    if list(stage.rglob("*.w1292of")):
        raise ValueError("isolated diagnostic keys must never be bundled")
    for p in stage.rglob("*"):
        if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
            raise ValueError(f"hardware stage contains a link: {p}")
        if p.suffix.lower() in (".esm", ".esp", ".omwsave", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            raise ValueError(f"owner data in hardware stage: {p}")
    subprocess.run([sys.executable, str(args.host_tools / "sfo.py"), "--title",
                    "OpenMW PS3 WP1292 Menu Upgrade Isolation", "--appid", "OMWP00010",
                    "-f", str(ROOT / "config/param-openmw-wp1292-menu-upgrade-isolation.xml"),
                    str(stage / "PARAM.SFO")], check=True)
    entries = common.manifest_for(stage)
    manifest = output / "PAYLOAD-SHA256SUMS"
    manifest.write_text("".join(f"{digest}  ./{path.as_posix()}\n" for digest, path in entries),
                        encoding="utf-8", newline="\n")
    result = json.loads((output / "result.json").read_text())
    result.update({
        "work_package": "WP-1292-MENU-UPGRADE-ISOLATION",
        "source_work_package": "WP-1291-MAIN-MENU-LOG-ISOLATION",
        "title": "OpenMW PS3 WP1292 Menu Upgrade Isolation", "version": "02.35",
        "linked_elf_sha256": LINKED_SHA256, "eboot_sha256": EBOOT_SHA256,
        "eboot_bytes": (stage / "USRDIR/EBOOT.BIN").stat().st_size,
        "payload_manifest_sha256": common.sha256_file(manifest), "stage_files": len(entries),
        "fresh_control_profile_slot": "OPENMWPS3-W1292",
        "legacy_route_probes_isolated": list(LEGACY_ROUTE_NAMES),
        "legacy_installed_files_deleted": False,
        "retained_video_sentinels_ignored": True,
        "physical_ps3_evidence": False,
        "physical_runtime_stability": "pending_wp1292_hardware_check",
        "passive_package_sentinel": "USRDIR/openmw/wp1292-menu-upgrade-isolation.enabled",
        "isolation_baseline": "hash-locked WP1291 with legacy route paths and durable log names isolated",
    })
    # Do not carry forward obsolete version-labelled trace metadata.
    result.pop("wp1291_unique_durable_logs", None)
    result["wp1292_unique_durable_logs"] = True
    for key, value in list(result.items()):
        if isinstance(value, str) and value.startswith("/dev_hdd0/tmp/"):
            result[key] = value.replace("1291", "1292")
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "manifest_sha256": result["payload_manifest_sha256"],
                      "sfo_sha256": common.sha256_file(stage / "PARAM.SFO"),
                      "eboot_bytes": result["eboot_bytes"], "files": len(entries)}))


if __name__ == "__main__":
    main()
