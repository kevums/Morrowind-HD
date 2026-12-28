"""Correlate the closed 64 KiB fault with the retained native function prologue."""
import json
from pathlib import Path
import re
import struct
from build_main_stack_wp1428 import ROOT,OUT,digest,elf

def main():
    evidence=ROOT/'reports/runtime/wp1428-main-stack-control-0001'
    closed=json.loads((evidence/'host-closure.json').read_bytes())
    assert closed['owned_processes_stopped'] and closed['exclusive_lease_probe_passed']
    logpath=evidence/'RPCS3.log'; log=logpath.read_text(encoding='utf-8-sig')
    faults=re.findall(r'Thread \(main_thread\) \[(0x[0-9a-f]+)\]\} VM: Access violation writing location (0x[0-9a-f]+)',log)
    assert len(faults)==1
    pc,address=map(lambda x:int(x,16),faults[0]); assert (pc,address)==(0x241e770,0xcfffef10)
    assert 'Stack: 0xd0001000..0xd0010fff' in log
    rawpath=OUT/'openmw-wp1428-v3-raw.elf'; data=rawpath.read_bytes(); sections=elf(data)[1]
    symbols=sections['.symtab']; names=sections['.strtab']; table=data[names[4]:names[4]+names[5]]
    matches=[]
    opd=sections['.opd']
    for off in range(symbols[4],symbols[4]+symbols[5],symbols[9]):
        name,info,other,index,value,size=struct.unpack_from('>IBBHQQ',data,off)
        label=table[name:table.index(b'\0',name)].decode()
        if '11Penetration' not in label: continue
        # ELFv1 PowerPC64 function symbols normally point to an .opd descriptor.
        entry=struct.unpack_from('>Q',data,opd[4]+value-opd[3])[0] if opd[3]<=value<opd[3]+opd[5] else value
        if entry==pc: matches.append(dict(name=label,symbol_address=value,code_address=entry,size=size))
    assert len(matches)==1
    text=sections['.text']; offset=text[4]+pc-text[3]
    words={hex(n):hex(struct.unpack_from('>I',data,offset+n)[0]) for n in (0x14,0x20,0xac)}
    assert words=={'0x14':'0x3c00ffff','0x20':'0x60006710','0xac':'0x7c21016a'}
    frame=0x10000-0x6710
    out=ROOT/'reports/input/wp1428-stack-fault-analysis-v1.json'; assert not out.exists()
    report=dict(work_package='WP-1428',closed_control_session=closed['session_id'],
        log=str(logpath),log_sha256=digest(logpath),native_raw=str(rawpath),native_raw_sha256=digest(rawpath),
        emulator_reported_code_address=hex(pc),function=matches[0],prologue_instruction_words=words,
        main_stack_base=hex(0xd0001000),main_stack_bytes=65536,fault_write_address=hex(address),
        fault_bytes_below_stack=0xd0001000-address,penetration_stack_frame_bytes=frame,
        fault_is_outside_allocated_main_stack=True,
        interpretation='The matching function begins by reserving 39,152 bytes with stdux; the emulator reports an unmapped write 8,432 bytes below the main stack. This reproduces the physical trace boundary before intro playback.',
        limit='RPCS3 reports the function/block entry address; the log does not independently identify the exact executing instruction. Physical success of the larger-stack build is pending.')
    out.write_text(json.dumps(report,indent=2)+'\n')
    print('WP1428_STACK_FAULT_CORRELATED below_stack_bytes=8432 penetration_frame_bytes=39152')

if __name__=='__main__': main()
