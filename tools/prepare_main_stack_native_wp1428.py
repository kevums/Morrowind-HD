"""Audit the process segment and create code-identical 1 MiB/64 KiB executables."""
import copy
import json
from pathlib import Path
import re
import struct
import subprocess

from build_main_stack_wp1428 import ROOT, BASE, BASE_SHA, OUT, digest, parameters, code_sections
from build_intro_media_wp1415 import SDK
from patch_menu_upgrade_isolation_wp1292 import executable_ranges

def main():
    checked={}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True); v=digest(p)
        assert h is None or v==h,str(p)
        checked[str(p)]=v; return p
    def load(p,h=None): return json.loads(watch(p,h).read_bytes())
    base=load(BASE,BASE_SHA); ip=OUT/'candidate-identity.json'; native=load(ip)
    assert native['link_passed'] and native['inputs_unchanged'] and native['source_restored']
    assert native['control_reproduced_exactly'] and native['control_sha256']==base['raw_sha256']
    assert native['units']==base['units'] and (native['rebuilt_game_objects'],native['retained_game_objects'])==(0,60)
    for p,h in native['watched_input_sha256'].items(): watch(p,h)
    extra=native['extra_link_objects']; assert len(extra)==1
    watch(extra[0]['path'],extra[0]['sha256']); watch(extra[0]['source'],extra[0]['source_sha256'])
    raw=watch(OUT/'openmw-wp1428-v3-raw.elf',native['raw_sha256'])
    linked=watch(OUT/'openmw-wp1428-v3-linked.elf')
    assert parameters(raw.read_bytes(),0x100000)==parameters(linked.read_bytes(),0x100000)
    assert native['retained_game_objects_identical_to_wp1427']
    assert code_sections(raw.read_bytes())==native['code_sections_candidate']
    assert code_sections((BASE.parent/'openmw-wp1427-v1-raw.elf').read_bytes())==native['code_sections_parent']
    for line in watch(OUT/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    restored=load(OUT/'FULL-RESTORATION-RECHECK.json'); assert restored['passed'] and len(restored['files'])==39
    final=watch(OUT/'finalize.log').read_text(); assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    verify=watch(ROOT/'tools/verify_ps3_linked_elf_import_table.py'); watch(__file__)
    imports=json.loads(subprocess.check_output(['python3',str(verify),str(linked)]))
    assert imports['passed'] and imports['import_count_total']==585
    audit=dict(work_package='WP-1428',verification_passed=True,native_identity=str(ip),
        native_identity_sha256=digest(ip),source_restored=True,control_reproduced_exactly=True,
        control_sha256=native['control_sha256'],raw_sha256=digest(raw),linked_sha256=digest(linked),
        retained_game_objects=60,rebuilt_game_objects=0,added_process_parameter_objects=1,
        retained_game_objects_identical_to_wp1427=True,explicit_main_stack_bytes=1048576,
        process_parameters=parameters(linked.read_bytes(),1048576),import_count=585,
        physical_ps3_tested=False,hardware_freeze_resolved=False,checked_files_sha256=checked)
    ap=ROOT/'reports/renderer/wp1428-main-stack-link-audit-v2.json'; assert not ap.exists()
    ap.write_text(json.dumps(audit,indent=2)+'\n')
    boot=load(ROOT/'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1/boot-isolation.json')
    before=linked.read_bytes(); after=before; ranges=executable_ranges(before); changes=[]
    probes=set(re.findall(rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)',before))
    assert len(probes)==148
    instructions=[(r['old'],r['new'].replace('1369','1428'),len(r['offsets'])) for r in boot['replacements']]
    instructions.append(('/dev_hdd0/tmp/openmw_ps3_w1427_bullet_sweep.txt','/dev_hdd0/tmp/openmw_ps3_w1428_bullet_sweep.txt',1))
    for old,new,count in instructions:
        a,b=old.encode()+b'\0',new.encode()+b'\0'; assert len(a)==len(b) and a!=b and b not in after
        offsets=[m.start() for m in re.finditer(re.escape(a),after)]; assert len(offsets)==count
        assert all(not (o<y and o+len(a)>x) for o in offsets for x,y in ranges)
        after=after.replace(a,b); changes.append(dict(old=old,new=new,offsets=offsets))
    assert len(changes)==153 and len(ranges)==5 and all(before[a:b]==after[a:b] for a,b in ranges)
    original_isolated=after
    for role,size in [('candidate',1048576),('control',65536)]:
        if role=='control':
            p=parameters(after,1048576); data=bytearray(after)
            struct.pack_into('>I',data,p['offset']+20,size); after=bytes(data)
            diffs=[i for i,(a,b) in enumerate(zip(original_isolated,after)) if a!=b]
            assert diffs==[p['offset']+21]
            cp=OUT/'control-64k-identity.json'
            cp.write_text(json.dumps(dict(work_package='WP-1428-CONTROL',parent_identity=str(ip),
                parent_identity_sha256=digest(ip),main_stack_bytes=size,
                parameter_only_byte_offsets=diffs,executable_sections_identical=True),indent=2)+'\n')
            cap=ROOT/'reports/renderer/wp1428-main-stack-64k-control-audit-v2.json'
            ca=copy.deepcopy(audit); ca.update(native_identity=str(cp),native_identity_sha256=digest(cp),
                explicit_main_stack_bytes=size,process_parameters=parameters(after,size),control_only=True,
                candidate_audit_sha256=digest(ap),parameter_only_byte_offsets=diffs)
            cap.write_text(json.dumps(ca,indent=2)+'\n')
            identity,aa=cp,cap
        else: identity,aa=ip,ap
        parameters(after,size); assert code_sections(after)==code_sections(original_isolated)
        iso=ROOT/('artifacts/diagnostics/wp1428-main-stack-'+('64k-control-' if role=='control' else '')+'isolated-nativepack-v2')
        assert not iso.exists(); iso.mkdir()
        target=iso/'openmw-wp1428-runtime-linked.elf'; target.write_bytes(after)
        imports=json.loads(subprocess.check_output(['python3',str(verify),str(target)]))
        assert imports['passed'] and imports['import_count_total']==585
        subprocess.run([str(SDK/'bin/make_self_npdrm'),str(target),str(iso/'EBOOT.BIN'),
            'UP0001-OMWP00010_00-0000000000000000'],check=True)
        record=copy.deepcopy(boot); record.update(work_package='WP-1428-RUNTIME-ISOLATION',role=role,
            source_sha256=digest(linked),linked_sha256=digest(target),eboot_sha256=digest(iso/'EBOOT.BIN'),
            bytes=len(after),replacements=changes,native_identity_sha256=digest(identity),native_audit_sha256=digest(aa),
            fresh_profile='OPENMWPS3-W1428',explicit_main_stack_bytes=size,hardware_freeze_resolved=False,
            hardware_package_promoted=False,isolation_tool_sha256=digest(__file__),code_sections_unchanged=5,imports_passed=True)
        (iso/'boot-isolation.json').write_text(json.dumps(record,indent=2)+'\n')
    print('WP1428_NATIVE_PASS candidate_stack=1048576 control_stack=65536 code_identical=1 difference_bytes=1',flush=True)

if __name__=='__main__': main()
