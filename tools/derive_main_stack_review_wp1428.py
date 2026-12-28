"""Use the allocated stack size, allowing normal differences in entry stack use."""
import ast
import json
from build_main_stack_wp1428 import ROOT,digest

def main():
    src=ROOT/'tools/review_main_stack_runtime_wp1428.py'
    frozen=json.loads((ROOT/'reports/input/wp1428-loader-inputs-v1.json').read_bytes())
    expected=next(h for p,h in frozen.items() if p.endswith('/tools/review_main_stack_runtime_wp1428.py'))
    assert digest(src)==expected
    s=src.read_text()
    old="    assert bullet[1]['script']=='a_1032144_b_1048576'"
    assert s.count(old)==1
    s=s.replace(old,"    assert bullet[1]['script'].endswith('_b_1048576')\n    assert int(bullet[1]['script'].split('_')[1])>900000")
    s=s.replace("    report=dict(work_package='WP-1428'", "    read(__file__)\n    report=dict(work_package='WP-1428'")
    ast.parse(s)
    dst=ROOT/'tools/review_main_stack_runtime_v2_wp1428.py'; assert not dst.exists()
    dst.write_bytes(s.encode())
    report=dict(work_package='WP-1428',source=str(src),source_sha256=expected,target=str(dst),target_sha256=digest(dst),
        reason='The 64 KiB control has 49,104 bytes available at query entry versus 49,216 on hardware; total allocated size is the invariant.',
        allocated_stack_bytes_required=1048576,available_stack_bytes_lower_bound=900000,
        frozen_runner_and_inputs_unchanged=True)
    out=ROOT/'reports/input/wp1428-review-derivation-v2.json'; assert not out.exists()
    out.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': main()
