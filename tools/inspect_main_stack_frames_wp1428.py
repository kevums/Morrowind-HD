"""Record the native EPA prologue without running or changing guest code."""
import json
import subprocess
from pathlib import Path
from build_main_stack_wp1428 import ROOT,BASE,BASE_SHA,digest,elf

def main():
    assert digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes())
    unit=next(u for u in base['units'] if 'btGjkEpa2' in u['target'])
    obj=Path(unit['candidate_object']); assert digest(obj)==unit['candidate_sha256']
    section=next(n for n in elf(obj.read_bytes())[1] if n.startswith('.text.') and '11Penetration' in n)
    tool=Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75/ppu/bin/ppu-objdump')
    command=[str(tool),'-drC','--section='+section,'--stop-address=0xc0',str(obj)]
    assembly=subprocess.check_output(command,text=True)
    print(assembly)
    assert 'lis     r0,-1' in assembly and 'ori     r0,r0,26384' in assembly and 'stdux   r1,r1,r0' in assembly
    report=dict(work_package='WP-1428',source_object=str(obj),source_object_sha256=digest(obj),
        tool=str(tool),tool_sha256=digest(tool),command=command,assembly=assembly,
        penetration_frame_bytes=65536-26384,hardware_stack_bytes=65536,
        hardware_remaining_at_sweep_entry=49216,
        note='The linked instrumented penetration frame alone is 39,152 bytes; intervening call frames also consume stack. Runtime fault correlation is separate.')
    out=ROOT/'reports/input/wp1428-native-stack-prologue-v1.json'; assert not out.exists()
    out.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': main()
