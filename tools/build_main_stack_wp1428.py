"""Reproduce WP1427 and link an explicit main-thread stack, retaining all 60 units."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess

from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from reproduce_native_link_wp1316 import archive_members

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-nativepack-v1/candidate-identity.json'
BASE_SHA='d7c73a0f9e9113b2cdbc976433d185c3a82c61f14cd0397c618eb8da2f693a04'
OUT=ROOT/'artifacts/diagnostics/wp1428-main-stack-nativepack-v3'
SCRATCH=Path('/home/kevums/.cache/openmw-ps3/wp1428-main-stack-link-v3')
SOURCE=ROOT/'platform/ps3/runtime/ProcessParameters.c'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def elf(data):
    assert data[:6]==b'\x7fELF\x02\x02'
    phoff,shoff=struct.unpack_from('>QQ',data,32)
    phsize,phnum,shsize,shnum,shstr=struct.unpack_from('>HHHHH',data,54)
    ph=[struct.unpack_from('>IIQQQQQQ',data,phoff+i*phsize) for i in range(phnum)]
    sh=[struct.unpack_from('>IIQQQQIIQQ',data,shoff+i*shsize) for i in range(shnum)]
    table=data[sh[shstr][4]:sh[shstr][4]+sh[shstr][5]]
    sections={table[s[0]:].split(b'\0',1)[0].decode():s for s in sh}
    return ph,sections

def parameters(data,expected):
    ph,sections=elf(data)
    p=[p for p in ph if p[0]==0x60000001]; assert len(p)==1
    if expected is None:
        assert p[0][5]==p[0][6]==0 and '.sys_proc_param' not in sections
        return None
    s=sections['.sys_proc_param']; p=p[0]
    assert p[2]==s[4] and p[3]==s[3] and p[5]==p[6]==s[5]==32
    assert any(x[0]==1 and x[2]<=s[4] and s[4]+32<=x[2]+x[5] and
               x[3]+s[4]-x[2]==s[3] for x in ph)
    values=struct.unpack_from('>8I',data,s[4])
    assert values==(32,0x13bcc5f6,0x9000,0x192001,1000,expected,0x100000,0),values
    return dict(offset=s[4],address=s[3],values=values,stack_bytes=expected)

def code_sections(data):
    return {n:dict(address=s[3],bytes=s[5],sha256=hashlib.sha256(data[s[4]:s[4]+s[5]]).hexdigest())
            for n,s in elf(data)[1].items() if s[2]&4 and s[5]}

def main():
    assert not OUT.exists() and not SCRATCH.exists()
    checked={}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True); v=digest(p)
        assert h is None or v==h,str(p)
        checked[str(p)]=v; return p
    base=json.loads(watch(BASE,BASE_SHA).read_bytes())
    oldraw=watch(BASE.parent/'openmw-wp1427-v1-raw.elf',base['raw_sha256'])
    parameters(oldraw.read_bytes(),None)
    assert len(base['units'])==60 and len(base['archives'])==5
    for row in base['units']: watch(row['candidate_object'],row['candidate_sha256'])
    for group in ('retained_root_controls','engine_applied_copies'):
        for row in base[group].values(): watch(row['path'],row['sha256'])
    command=list(base['link_command']); compiler=watch(command[0]); ar=watch(compiler.with_name('ppu-ar'))
    archive_paths={a['path'] for a in base['archives']}
    for a in command:
        if a.endswith(('.a','.obj','.o')) and a not in archive_paths:
            watch(Path(a) if Path(a).is_absolute() else ENGINE/a)
    watch(SOURCE); watch(__file__)
    OUT.mkdir(parents=True); SCRATCH.mkdir(parents=True)
    report=copy.deepcopy(base)
    report.update(work_package='WP-1428',parent_identity=str(BASE),parent_identity_sha256=BASE_SHA,
        baseline=str(BASE),baseline_sha256=BASE_SHA,archives=[],rebuilt_game_objects=0,
        retained_game_objects=60,added_process_parameter_objects=1,engine_sources_changed=False,
        runtime_tested=False,hardware_freeze_resolved=False,link_passed=False,
        full_control_relink_performed=False,control_reproduced_exactly=False,source_restored=True)
    temporary=[]
    try:
        for old in base['archives']:
            origin=watch(old['original']); members=archive_members(origin)
            selected=[u for u in base['units'] if u['archive']==str(origin)]
            replacements={Path(u['candidate_object']).name:u for u in selected}
            assert len(replacements)==len(selected)
            for n,u in replacements.items(): assert members.count((n,u['original_sha256']))==1
            archive=SCRATCH/Path(old['path']).name; assert archive not in temporary
            shutil.copyfile(origin,archive); temporary.append(archive)
            subprocess.run([str(ar),'rD',str(archive)]+[u['candidate_object'] for u in selected],check=True)
            assert digest(archive)==old['sha256']
            assert archive_members(archive)==[(n,replacements[n]['candidate_sha256']
                if n in replacements and h==replacements[n]['original_sha256'] else h) for n,h in members]
            assert command.count(old['path'])==1; command[command.index(old['path'])]=str(archive)
            report['archives'].append(dict(old,path=str(archive),changed_members=[],
                baseline_control_reproduced_exactly=True,baseline_control_sha256=old['sha256']))
        control=SCRATCH/'control.elf'; temporary.append(control)
        command[command.index('-o')+1]=str(control); report['control_link_command']=list(command)
        print('WP1428_CONTROL_LINK_BEGIN retained_units=60 archives=5',flush=True)
        subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
        assert digest(control)==base['raw_sha256']
        report.update(full_control_relink_performed=True,control_reproduced_exactly=True,control_sha256=digest(control))
        obj=OUT/'ProcessParameters.c.obj'; gcc=watch(compiler.with_name('ppu-gcc'))
        sdk=gcc.parents[2]; watch(sdk/'ppu/include/sys/process.h')
        compile_command=[str(gcc),'-Os','-mminimal-toc','-I'+str(sdk/'ppu/include'),'-MMD','-MF',str(obj)+'.d','-c',str(SOURCE),'-o',str(obj)]
        subprocess.run(compile_command,env=sdk_environment(compile_command),check=True)
        # No executable code or ordinary initialized/uninitialized data is added.
        assert not code_sections(obj.read_bytes())
        assert elf(obj.read_bytes())[1]['.sys_proc_param'][5]==32
        report['extra_link_objects']=[dict(path=str(obj),sha256=digest(obj),source=str(SOURCE),
            source_sha256=digest(SOURCE),compile_command=compile_command,purpose='main process parameters')]
        raw=OUT/'openmw-wp1428-v3-raw.elf'; temp=SCRATCH/raw.name; temporary.append(temp)
        command.insert(command.index('-o'),str(obj)); command[command.index('-o')+1]=str(temp)
        report['executed_link_command']=list(command)
        print('WP1428_CANDIDATE_LINK_BEGIN stack_bytes=1048576',flush=True)
        subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
        shutil.copyfile(temp,raw); command[command.index('-o')+1]=str(raw); report['link_command']=command
        params=parameters(raw.read_bytes(),0x100000)
        before_code=code_sections(oldraw.read_bytes()); after_code=code_sections(raw.read_bytes())
        # Introducing a global symbol can reorder GNU ld's branch stubs. The
        # source objects and code extents stay fixed; do not demand equal branch
        # displacements across separate links. The later 64 KiB control is made
        # from this exact linked ELF and must have byte-identical code.
        assert before_code.keys()==after_code.keys()
        assert all((before_code[n]['address'],before_code[n]['bytes'])==
                   (after_code[n]['address'],after_code[n]['bytes']) for n in before_code)
        report.update(raw_sha256=digest(raw),raw_bytes=raw.stat().st_size,process_parameters=params,
            executable_sections_identical_to_wp1427=before_code==after_code,
            code_sections_parent=before_code,code_sections_candidate=after_code,
            retained_game_objects_identical_to_wp1427=True,link_passed=True)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(watch(BASE.parent/name),OUT/name)
    finally:
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']; report['watched_input_sha256']=checked
        (OUT/'candidate-identity.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['inputs_unchanged'] and report['link_passed']
    for p in temporary:
        assert p.resolve().parent==SCRATCH.resolve(); p.unlink()
    SCRATCH.rmdir()
    print('WP1428_LINK_PASS stack_bytes=1048576 retained_objects_exact=60 control_exact=1',flush=True)

if __name__=='__main__': main()
