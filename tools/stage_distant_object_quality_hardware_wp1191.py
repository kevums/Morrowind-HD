#!/usr/bin/env python3
"""Create the save-safe WP1191 scalable distant-object update stage."""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys
from pathlib import Path
import stage_physical_video_handoff_wp939 as stage_wp939

ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1190-ps3-controller-glyphs-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1191-distant-object-quality-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1191-distant-object-quality-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1191-distant-object-quality.xml"
BASE_MANIFEST_SHA256 = "8ecf05b9f356219e416c7cc2184398b8c87d046b4f67273879aa048931809b46"
EBOOT_SHA256 = "6650ae404ae2c9e7f7996d7d5953cabf5aca61d1a39be1a1092e64a6c7757802"
SENTINEL = Path("USRDIR/openmw/wp1191-distant-object-quality.enabled")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args(); host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve(); building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists(): raise FileExistsError(f"refusing to replace WP1191 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256: raise ValueError("WP1190 base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256: raise ValueError("WP1191 EBOOT drifted")
    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2); stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    (stage / SENTINEL).write_text("WP1191 scales distant natural-object residency with the graphics preset.\n", encoding="utf-8", newline="\n")
    subprocess.run([sys.executable, str(host_tools / "sfo.py"), "--title", "OpenMW PS3 WP1191 SCALABLE DISTANT", "--appid", "OMWP00010", "-f", str(PARAM_XML), str(stage / "PARAM.SFO")], check=True)
    entries = stage_wp939.manifest_for(stage); manifest = building / "PAYLOAD-SHA256SUMS"
    manifest.write_text("".join(f"{d}  ./{p.as_posix()}\n" for d,p in entries), encoding="utf-8", newline="\n")
    result_path = building / "result.json"; result = json.loads(result_path.read_text(encoding="utf-8"))
    result.update({"work_package":"WP-1191-DISTANT-OBJECT-QUALITY-HARDWARE","source_work_package":"WP-1191-DISTANT-OBJECT-QUALITY","title":"OpenMW PS3 WP1191 SCALABLE DISTANT","version":"02.05","eboot_sha256":EBOOT_SHA256,"eboot_bytes":EBOOT.stat().st_size,"payload_manifest_sha256":stage_wp939.sha256_file(manifest),"stage_files":len(entries),"graphics_quality_presets":{"performance":[50,2048,96,4],"balanced":[75,3072,124,2],"quality":[100,4096,152,1]},"near_mixed_detail_radius":2048,"rpcs3_evidence":"reports/runtime/wp1191-distant-object-quality-rpcs3-0007","existing_save_files_preserved":True,"bethesda_game_data_included":False,"physical_hardware_result":"pending"})
    result_path.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n"); building.rename(output_root)
    print(json.dumps(result,sort_keys=True)); return 0
if __name__ == "__main__": raise SystemExit(main())
