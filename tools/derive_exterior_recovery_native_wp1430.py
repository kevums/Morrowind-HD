"""Derive the retained one-unit native pipeline, now for scene.cpp."""
import ast
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from prepare_exterior_recovery_wp1430 import digest

def main():
    rows=[]
    def derive(src,dst,edits=()):
        text=(ROOT/src).read_text()
        for a,b in [('1429','1430'),('epa-heap','exterior-recovery'),('epa_heap','exterior_recovery')]:
            text=text.replace(a,b)
        for a,b in edits:
            assert a in text,(src,a)
            text=text.replace(a,b)
        if dst.endswith('.py'): ast.parse(text)
        p=ROOT/dst; assert not p.exists(); p.write_bytes(text.encode())
        rows.append(dict(source=src,source_sha256=digest(ROOT/src),target=dst,target_sha256=digest(p)))
    derive('tools/compile_epa_heap_trace_wp1429.py','tools/compile_exterior_recovery_trace_wp1430.py',[
        ("'real_bullet_comparison', 'original_operations_retained', 'collision_results_identical'","'scene_recovery_contract_passed', 'source_transform_matches'"),
        ("endswith('/StartupScriptTrace.hpp')","endswith('/ExteriorTransitionRecovery.hpp')")])
    derive('tools/audit_epa_heap_trace_wp1429.py','tools/audit_exterior_recovery_trace_wp1430.py',[
        ("host['original_operations_retained']","host['scene_recovery_contract_passed']")])
    derive('tools/build_epa_heap_trace_wp1429.py','tools/build_exterior_recovery_trace_wp1430.py')
    derive('tools/prepare_epa_heap_native_wp1429.py','tools/prepare_exterior_recovery_native_wp1430.py',[
        ('openmw-wp1427-v1-raw.elf','openmw-wp1429-v1-raw.elf')])
    derive('tools/audit_epa_heap_isolation_wp1429.py','tools/audit_exterior_recovery_isolation_wp1430.py')
    for kind in ('link','finish'):
        src='scripts/'+kind+'-epa-heap'+('-native' if kind=='finish' else '')+'-wp1429.sh'
        derive(src,src.replace('1429','1430').replace('epa-heap','exterior-recovery'))
    out=ROOT/'reports/input/wp1430-native-tool-derivation-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1430',derivations=rows),indent=2)+'\n').encode())

if __name__=='__main__': main()
