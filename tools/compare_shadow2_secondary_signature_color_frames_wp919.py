#!/usr/bin/env python3
"""Compare WP918, WP919, and WP913 frames to isolate secondary COLOR1."""
from __future__ import annotations
import argparse, json
from pathlib import Path
try:
    from compare_input_view_signature_color_frames_wp915 import compare as inherited_compare
except ModuleNotFoundError:
    from tools.compare_input_view_signature_color_frames_wp915 import compare as inherited_compare

def compare(shadow2: Path, secondary: Path, signature: Path) -> dict[str, object]:
    r=inherited_compare(shadow2,secondary,signature); c=str(r["classification"])
    no=c=="view_position_output_no_side_effect"; complete=c=="view_position_output_reproduces_complete_signature_side_effect"; partial=c=="view_position_output_reproduces_partial_signature_side_effect"; distinct=c=="view_position_output_has_distinct_outside_target_effect"
    classification=("secondary_color_reproduces_complete_signature_side_effect" if complete else "secondary_color_reproduces_partial_signature_side_effect" if partial else "secondary_color_no_side_effect" if no else "secondary_color_has_distinct_outside_target_effect" if distinct else "inconclusive")
    return {"schema_version":1,"work_package":"WP-919","classification":classification,"dimensions_match":r["dimensions_match"],"width":r["width"],"height":r["height"],"diagnostic_target_box":r["diagnostic_target_box"],"shadow2_vs_secondary_differing_pixels":r["minimal_vs_view_position_differing_pixels"],"shadow2_vs_secondary_target_differing_pixels":r["minimal_vs_view_position_target_differing_pixels"],"shadow2_vs_secondary_outside_target_differing_pixels":r["minimal_vs_view_position_outside_target_differing_pixels"],"shadow2_vs_secondary_differing_bounding_box":r["minimal_vs_view_position_differing_bounding_box"],"shadow2_vs_signature_differing_pixels":r["minimal_vs_signature_differing_pixels"],"secondary_difference_matching_signature_pixels":r["view_position_difference_matching_signature_pixels"],"secondary_color_no_side_effect":no,"secondary_color_reproduces_complete_signature_side_effect":complete,"secondary_color_reproduces_partial_signature_side_effect":partial,"secondary_color_has_distinct_outside_target_effect":distinct,"shadow2_present_sha256":r["minimal_present_sha256"],"secondary_present_sha256":r["view_position_present_sha256"],"signature_present_sha256":r["signature_present_sha256"],"ordinary_single_player_owner_world_visible":False,"physical_ps3_evidence":False,"passed":r["passed"]}
def main()->int:
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--shadow2",type=Path,required=True);p.add_argument("--secondary",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compare(a.shadow2,a.secondary,a.signature);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n");print(json.dumps(r,sort_keys=True));return 0 if r["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
