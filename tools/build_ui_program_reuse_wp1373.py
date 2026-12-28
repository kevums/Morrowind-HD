#!/usr/bin/env python3
"""Relink the four UI program-binding consumers over the v2.43 diagnostic code."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from prepare_ui_program_reuse_wp1373 import BASE, BASE_SHA, digest
from reproduce_native_link_wp1316 import archive_members


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler-result',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--scratch',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve(); scratch=args.scratch.resolve()
    assert not out.exists() and not scratch.exists() and out != scratch
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h
        return path
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    baseline=read(BASE,BASE_SHA)
    compiled=read(args.compiler_result)
    assert compiled['work_package']=='WP-1373' and compiled['baseline_sha256']==BASE_SHA
    assert all(compiled[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for path,h in compiled['watched_input_sha256'].items(): watch(path,h)
    current={u['target']:u for u in compiled['units']}
    previous={u['target']:u for u in baseline['units']}
    targets=set(compiled['objects'])
    assert len(targets)==4
    assert current.keys()==previous.keys() and len(current)==39
    assert all(current[t]==previous[t] for t in current if t not in targets)
    for unit in current.values():
        obj=watch(unit['candidate_object'],unit['candidate_sha256'])
        watch(str(obj)+'.d',unit['generated_dependencies_sha256'])
    watch(__file__)
    report=copy.deepcopy(compiled)
    report.update(diagnostic_only=False,compiler_result=str(args.compiler_result.resolve()),
        compiler_result_sha256=digest(args.compiler_result),rebuilt_game_objects=4,retained_game_objects=35,
        archives=[],runtime_tested=False)
    for key in ('source_identity','source_identity_sha256','engine_applied_copies',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256','sdl_archive',
        'sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        report[key]=copy.deepcopy(baseline[key])
    out.mkdir(parents=True); scratch.mkdir(parents=True)
    scratch_files=[]
    try:
        command=list(baseline['link_command'])
        ar=Path(command[0]).with_name('ppu-ar')
        for old in baseline['archives']:
            origin=watch(old['original'])
            units=[u for u in current.values() if u['archive']==str(origin)]
            replacements={Path(u['candidate_object']).name:u for u in units}
            assert len(replacements)==len(units)
            members=archive_members(origin)
            for name,unit in replacements.items():
                assert [h for n,h in members if n==name]==[unit['original_sha256']]
            archive=scratch/Path(old['path']).name
            shutil.copyfile(origin,archive); scratch_files.append(archive)
            subprocess.run([str(ar),'rD',str(archive)]+[u['candidate_object'] for u in units],check=True)
            assert archive_members(archive)==[(n,replacements[n]['candidate_sha256'] if n in replacements else h) for n,h in members]
            unchanged=all(current[t]['archive']!=str(origin) for t in targets)
            if unchanged: assert digest(archive)==old['sha256']
            report['archives'].append(dict(original=str(origin),path=str(archive),sha256=digest(archive),
                member_count=len(members),ordered_members_verified=True,replaced_members=sorted(replacements),
                baseline_reproduced_exactly=unchanged))
            replace_link_input(command,Path(old['path']),archive)
        for target in targets:
            if current[target]['archive'] is None:
                replace_link_input(command,Path(previous[target]['candidate_object']),Path(current[target]['candidate_object']))
        raw=out/'openmw-wp1373-v1-raw.elf'
        command[command.index('-o')+1]=str(raw)
        report['link_command']=command
        for path,h in checked.items(): assert digest(Path(path))==h,path
        print('WP1373_LINK_BEGIN rebuilt=4 retained=35',flush=True)
        subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
        report.update(link_passed=True,raw_sha256=digest(raw),raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASE.parent/name,out/name)
    finally:
        report['changed_inputs']=[p for p,h in checked.items() if digest(Path(p))!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=checked
        (out/'candidate-identity.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['inputs_unchanged']
    for path in scratch_files:
        assert path.parent==scratch
        path.unlink()
    scratch.rmdir()
    print('WP1373_LINK_PASS sha256='+report['raw_sha256'],flush=True)


if __name__=='__main__': main()
