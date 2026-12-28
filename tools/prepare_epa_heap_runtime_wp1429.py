"""Create a private 64 KiB stack stress variant and ordinary-launch runtime fixtures."""
import ast
import copy
import json
import os
import struct
import subprocess
from pathlib import Path
from prepare_epa_heap_wp1429 import ROOT,digest
from build_main_stack_wp1428 import elf,code_sections,parameters
from build_intro_media_wp1415 import SDK

def main():
    checked={}; derived=[]
    def watch(p,h=None):
        p=Path(p); value=digest(p); assert h is None or h==value,str(p)
        checked[str(p)]=value; return p
    def load(p): return json.loads(watch(p).read_bytes())
    iso=ROOT/'artifacts/diagnostics/wp1429-epa-heap-isolated-nativepack-v1'
    boot=load(iso/'boot-isolation.json')
    audit=load(ROOT/'reports/renderer/wp1429-epa-heap-link-audit-v1.json')
    before=watch(iso/'openmw-wp1429-runtime-linked.elf',boot['linked_sha256']).read_bytes()
    parameters(before,None)
    ph,sections=elf(before); data=bytearray(before)
    first=ph[0]; assert first[0]==1 and first[2]==0 and first[3]==65536
    offset=(first[5]+7)&~7; end=offset+32
    assert end<ph[1][2] and before[first[5]:end]==bytes(end-first[5])
    assert all(not (s[1]!=8 and s[5] and s[4]<end and s[4]+s[5]>first[5]) for s in sections.values())
    phoff=struct.unpack_from('>Q',data,32)[0]; phsize=struct.unpack_from('>H',data,54)[0]
    # Extend only the existing read-only load segment into zero file padding.
    # No code, section address, entry point, import or relocation changes.
    struct.pack_into('>QQ',data,phoff+32,end,end)
    index=next(i for i,p in enumerate(ph) if p[0]==0x60000001)
    assert ph[index][5]==ph[index][6]==0
    struct.pack_into('>IIQQQQQQ',data,phoff+index*phsize,0x60000001,0,offset,
        first[3]+offset,first[3]+offset,32,32,8)
    struct.pack_into('>8I',data,offset,32,0x13bcc5f6,0x9000,0x192001,1000,65536,0x100000,0)
    after=bytes(data); assert len(after)==len(before) and code_sections(after)==code_sections(before)
    diffs=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b]
    allowed=set(range(phoff+32,phoff+48))|set(range(phoff+index*phsize,phoff+(index+1)*phsize))|set(range(offset,end))
    assert set(diffs)<=allowed
    stress=ROOT/'artifacts/diagnostics/wp1429-epa-heap-64k-isolated-nativepack-v1'
    assert not stress.exists(); stress.mkdir()
    target=stress/'openmw-wp1429-runtime-linked.elf'; target.write_bytes(after)
    verify=ROOT/'tools/verify_ps3_linked_elf_import_table.py'
    imports=json.loads(subprocess.check_output(['python3',str(verify),str(target)]))
    assert imports['passed'] and imports['import_count_total']==585
    subprocess.run([str(SDK/'bin/make_self_npdrm'),str(target),str(stress/'EBOOT.BIN'),
        'UP0001-OMWP00010_00-0000000000000000'],check=True)
    sa=copy.deepcopy(audit); sa.update(control_only=True,stress_stack_bytes=65536,
        linked_sha256=digest(target),executable_sections_identical=True,changed_byte_offsets=diffs)
    ap=ROOT/'reports/renderer/wp1429-epa-heap-64k-audit-v1.json'; assert not ap.exists()
    ap.write_bytes((json.dumps(sa,indent=2)+'\n').encode())
    sb=copy.deepcopy(boot); sb.update(role='64k-stack-stress-only',explicit_main_stack_bytes=65536,
        linked_sha256=digest(target),eboot_sha256=digest(stress/'EBOOT.BIN'),native_audit_sha256=digest(ap),
        deliverable=False,executable_sections_identical=True,changed_byte_offsets=diffs)
    (stress/'boot-isolation.json').write_bytes((json.dumps(sb,indent=2)+'\n').encode())
    base=ROOT/'artifacts/diagnostics/wp1428-main-stack-hardware-v1'; old=load(base/'result.json')
    rows=watch(base/'PAYLOAD-SHA256SUMS',old['payload_manifest_sha256']).read_text().splitlines()
    for role,source in [('candidate',iso),('64k',stress)]:
        fixture=ROOT/('artifacts/diagnostics/wp1429-epa-heap-'+('64k-' if role=='64k' else '')+'fixture-v1')
        assert not fixture.exists(); manifest=[]; record=load(source/'boot-isolation.json')
        for line in rows:
            h,n=line.split('  ./',1); src=watch(base/'stage'/n,h); dst=fixture/'stage'/n
            dst.parent.mkdir(parents=True,exist_ok=True)
            if n=='USRDIR/EBOOT.BIN': dst.write_bytes(watch(source/'EBOOT.BIN',record['eboot_sha256']).read_bytes())
            else: os.link(src,dst)
            manifest.append(digest(dst)+'  ./'+n)
        mf=fixture/'PAYLOAD-SHA256SUMS'; mf.write_bytes(('\n'.join(manifest)+'\n').encode()); watch(mf)
        identity=dict(old,work_package='WP-1429-TEST-FIXTURE',role=role,eboot_sha256=record['eboot_sha256'],
            native_identity_sha256=record['native_identity_sha256'],native_audit_sha256=record['native_audit_sha256'],
            fresh_profile=record['fresh_profile'],payload_manifest_sha256=digest(mf),test_fixture_only=True,
            changed_payloads=['USRDIR/EBOOT.BIN'])
        p=fixture/'result.json'; p.write_bytes((json.dumps(identity,indent=2)+'\n').encode()); watch(p)
    def derive(src,dst,edits=()):
        text=watch(ROOT/src).read_text().replace('1428','1429').replace('main-stack','epa-heap').replace('main_stack','epa_heap')
        text=text.replace('isolated-nativepack-v2','isolated-nativepack-v1').replace('link-audit-v2','link-audit-v1')
        for a,b in edits:
            assert a in text,(src,a); text=text.replace(a,b)
        p=ROOT/dst; assert not p.exists()
        if p.suffix=='.py': ast.parse(text)
        p.write_bytes(text.encode()); watch(p)
        derived.append(dict(source=src,source_sha256=digest(ROOT/src),target=dst,target_sha256=digest(p)))
    for src in ('scripts/run-main-stack-rpcs3-wp1428.ps1','scripts/wp1428-new-game-pad.py',
                'tests/fixtures/wp1428-new-game-loader-sequence.json','tools/prepare_main_stack_selection_wp1428.py',
                'scripts/close-main-stack-wp1428.ps1','scripts/invoke-main-stack-wp1428.ps1'):
        derive(src,src.replace('1428','1429').replace('main-stack','epa-heap').replace('main_stack','epa_heap'))
    derive('scripts/invoke-main-stack-wp1428.ps1','scripts/invoke-epa-heap-64k-wp1429.ps1',[
        ('wp1429-loader-mono-session-v1.out','wp1429-loader-64k-session-v1.out'),
        ('epa-heap-fixture-v1','epa-heap-64k-fixture-v1'),
        ('epa-heap-isolated-nativepack-v1','epa-heap-64k-isolated-nativepack-v1'),
        ('epa-heap-link-audit-v1','epa-heap-64k-audit-v1'),('epa-heap-mono-0001','epa-heap-64k-0001')])
    derive('tools/review_main_stack_runtime_v2_wp1428.py','tools/review_epa_heap_runtime_wp1429.py')
    derive('tools/review_main_stack_runtime_v2_wp1428.py','tools/review_epa_heap_64k_wp1429.py',[
        ('epa-heap-mono-0001','epa-heap-64k-0001'),("endswith('_b_1048576')","endswith('_b_65536')"),
        ('>900000','>40000'),('wp1429-loader-review-v1.json','wp1429-loader-64k-review-v1.json')])
    for n in ('scripts/run-native-session-rpcs3-wp1390.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1',
              'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1','tools/prepare_rpcs3_virtual_pad_profile.py'):
        watch(ROOT/n)
    p=ROOT/'reports/input/wp1429-runtime-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1429',derivations=derived,
        deliverable_process_header_absent=True,private_stress_stack_bytes=65536,guest_reads_while_running=False),indent=2)+'\n').encode()); watch(p)
    p=ROOT/'reports/input/wp1429-loader-inputs-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(checked,indent=2)+'\n').encode())
    print('WP1429_RUNTIME_READY ordinary_boot_and_64k_stack_stress=1',flush=True)
if __name__=='__main__': main()
