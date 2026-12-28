"""Record native frame reduction and the delivery/stress process-header distinction."""
import json
import re
from pathlib import Path
from prepare_epa_heap_wp1429 import ROOT,BASE,BASE_SHA,digest
from build_main_stack_wp1428 import elf,parameters,code_sections

def main():
    out=ROOT/'reports/input/wp1429-native-stack-analysis-v1.json'; assert not out.exists()
    checked={}
    def watch(p,h=None):
        p=Path(p); v=digest(p); assert h is None or v==h,str(p); checked[str(p)]=v; return p
    assert digest(BASE)==BASE_SHA
    base=json.loads(watch(BASE).read_bytes())
    prior=json.loads(watch(ROOT/'reports/input/wp1428-native-stack-prologue-v1.json').read_bytes())
    assert prior['penetration_frame_bytes']==39152
    p=ROOT/'artifacts/diagnostics/wp1429-epa-heap-nativepack-v1/candidate-identity.json'
    native=json.loads(watch(p).read_bytes()); assert len(native['units'])==60
    old={u['target']:u for u in base['units']}; new={u['target']:u for u in native['units']}
    changed=[t for t in old if old[t]!=new[t]]; assert len(changed)==1 and 'btGjkEpa2' in changed[0]
    watch(new[changed[0]]['candidate_object'],new[changed[0]]['candidate_sha256'])
    assembly=watch(ROOT/'artifacts/diagnostics/wp1429-epa-heap-native-objects-v1/assembly.txt').read_text()
    body=assembly.split('0000000000000000 <.btGjkEpaSolver2::Penetration(',1)[1]
    assert re.search(r'stdu\s+r1,-2112\(r1\)',body[:2400])
    assert re.search(r'ori\s+r3,r3,37024',body) and 'btAlignedAllocInternal(unsigned long, int)' in body
    delivery=watch(ROOT/'artifacts/diagnostics/wp1429-epa-heap-isolated-nativepack-v1/openmw-wp1429-runtime-linked.elf').read_bytes()
    stress=watch(ROOT/'artifacts/diagnostics/wp1429-epa-heap-64k-isolated-nativepack-v1/openmw-wp1429-runtime-linked.elf').read_bytes()
    parameters(delivery,None); parameters(watch(BASE.parent/'openmw-wp1427-v1-raw.elf',base['raw_sha256']).read_bytes(),None)
    assert code_sections(delivery)==code_sections(stress)
    program=next(p for p in elf(stress)[0] if p[0]==0x60000001)
    import struct
    fields=struct.unpack_from('>8I',stress,program[2]); assert fields[5]==65536
    assert not native.get('extra_link_objects')
    result=dict(work_package='WP-1429',original_penetration_frame_bytes=39152,candidate_penetration_frame_bytes=2112,
        scratch_heap_bytes=37024,scratch_alignment=16,rebuilt_game_objects=1,retained_game_objects=59,
        original_control_reproduced=native['control_reproduced_exactly'],
        delivery_process_parameter_segment_empty=True,wp1428_process_object_not_linked=True,
        private_stress_main_stack_bytes=fields[5],private_stress_executable_sections_identical=True,
        prologue=body[:2400],hardware_boot_success_not_established=True,checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1429_STACK_ANALYSIS_PASS frame=2112 heap=37024 hardware_acceptance_pending=1')
if __name__=='__main__': main()
