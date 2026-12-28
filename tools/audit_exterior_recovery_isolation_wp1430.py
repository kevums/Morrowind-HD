"""Reconstruct every isolated ELF data change, including the Bullet trace filename."""
import json
import re
from pathlib import Path
from prepare_exterior_recovery_wp1430 import ROOT,digest
from build_main_stack_wp1428 import parameters,code_sections

def main():
    out=ROOT/'reports/renderer/wp1430-exterior-recovery-isolation-audit-v1.json'; assert not out.exists()
    checked={}
    def watch(p,h=None):
        p=Path(p); value=digest(p); assert h is None or value==h,str(p); checked[str(p)]=value; return p
    iso=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-isolated-nativepack-v1'
    boot=json.loads(watch(iso/'boot-isolation.json').read_bytes())
    native=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-nativepack-v1'
    data=watch(native/'openmw-wp1430-v1-linked.elf',boot['source_sha256']).read_bytes()
    before=data; changes=[]
    for row in boot['replacements']:
        old,new=(row[k].encode()+b'\0' for k in ('old','new'))
        offsets=[m.start() for m in re.finditer(re.escape(old),data)]
        assert offsets==row['offsets'] and len(old)==len(new) and new not in data
        data=data.replace(old,new); changes.append(row)
    old=b'openmw_ps3_w1427_bullet_sweep.txt\0'; new=b'openmw_ps3_w1430_bullet_sweep.txt\0'
    offsets=[m.start() for m in re.finditer(re.escape(old),data)]
    assert len(offsets)==1 and new not in data
    data=data.replace(old,new); changes.append(dict(old=old[:-1].decode(),new=new[:-1].decode(),offsets=offsets))
    delivered=watch(iso/'openmw-wp1430-runtime-linked.elf',boot['linked_sha256']).read_bytes()
    assert data==delivered and len(changes)==153
    assert code_sections(before)==code_sections(delivered)
    parameters(before,None); parameters(delivered,None)
    watch(iso/'EBOOT.BIN',boot['eboot_sha256'])
    result=dict(work_package='WP-1430',passed=True,all_data_replacements_reconstructed=True,
        data_replacement_count=153,executable_sections_unchanged=5,process_parameter_segment_empty=True,
        linked_sha256=boot['linked_sha256'],eboot_sha256=boot['eboot_sha256'],replacements=changes,
        checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1430_ISOLATION_AUDIT_PASS data_replacements=153 code_unchanged=1 process_header_absent=1')
if __name__=='__main__': main()
