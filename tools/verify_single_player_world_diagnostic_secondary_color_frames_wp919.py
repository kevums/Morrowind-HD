#!/usr/bin/env python3
"""Classify the WP-919 secondary-COLOR1 framebuffer A/B."""
from __future__ import annotations
import argparse, json
from pathlib import Path
try:
    from verify_single_player_world_diagnostic_shadow2_color_frames_wp918 import verify as inherited_verify
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_shadow2_color_frames_wp918 import verify as inherited_verify

def verify(present: Path, absent: Path) -> dict[str, object]:
    result = inherited_verify(present, absent)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_worldlit_shadow2_vertex_color"
    black = inherited == "worldlit_shadow2_vertex_color_rasterized_black"
    eliminated = inherited == "worldlit_shadow2_vertex_color_eliminated"
    classification = ("visible_with_worldlit_secondary_vertex_color" if visible else
        "worldlit_secondary_vertex_color_rasterized_black" if black else
        "worldlit_secondary_vertex_color_eliminated" if eliminated else "inconclusive")
    result.update({"work_package": "WP-919", "inherited_wp918_classification": inherited,
        "classification": classification, "visible_with_worldlit_shadow2_vertex_color": False,
        "visible_with_worldlit_secondary_vertex_color": visible,
        "worldlit_secondary_vertex_color_rasterized_black": black,
        "worldlit_secondary_vertex_color_eliminated": eliminated,
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False, "passed": visible or black})
    return result

def main() -> int:
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--present",type=Path,required=True);p.add_argument("--absent",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    result=verify(a.present,a.absent);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n");print(json.dumps(result,sort_keys=True));return 0 if result["passed"] else 1
if __name__ == "__main__": raise SystemExit(main())
