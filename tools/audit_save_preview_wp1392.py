"""Independently audit retained controls, preview dependencies, archives and PS3 link."""
import argparse
import json
from pathlib import Path
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, PROBES, isolated_compile
from inspect_save_preview_build_wp1392 import ROOT,SOURCE,BASE,BASE_SHA,ENGINE_TARGETS
from prepare_save_preview_native_wp1392 import digest
from prepare_save_preview_wp1391 import transform
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); assert not args.output.exists()
    checked={}
    def watch(path,expected=None):
        p=Path(path).resolve(strict=True); h=checked.get(str(p)) or digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h; return p
    def read(p,expected=None): return json.loads(watch(p,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    prior=read(ROOT/'reports/renderer/wp1388-scene-clear-native-audit-v1.json',
        '6af9017a50faf5bd92fe7c08c49aa081e396de2db448ae2a288e8bdc74e57b1c')
    assert prior['verification_passed'] and prior['native_identity_sha256']==BASE_SHA
    for p,h in prior['checked_files_sha256'].items(): watch(p,h)
    native=read(args.native); compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    assert native['work_package']==compiled['work_package']=='WP-1392'
    assert native['baseline_sha256']==compiled['baseline_sha256']==BASE_SHA
    assert native['link_passed'] and not compiled['link_passed']
    for report in (native,compiled):
        assert all(report[k] for k in ('original_consumers_reproduced','all_consumers_compiled',
            'source_restored','inputs_unchanged'))
        assert not report['changed_inputs'] and not report['runtime_tested']
        assert (report['rebuilt_game_objects'],report['retained_game_objects'])==(6,39)
        for p,h in report['watched_input_sha256'].items(): watch(p,h)
        for p,h in report['protected_original_sha256'].items(): watch(p,h)
    assert native['units']==compiled['units'] and native['objects']==compiled['objects']
    assert set(compiled['excluded_probe_targets'])==PROBES
    old={u['target']:u for u in base['units']}; new={u['target']:u for u in native['units']}
    targets=set(compiled['objects'])
    assert len(old)==44 and len(new)==45 and len(targets)==6
    assert set(new)-set(old)=={ENGINE_TARGETS[1]}
    assert {Path(t).name for t in targets}=={'GameShellBootstrap.cpp.obj','LegacyGlRsxCommandSink.cpp.obj',
        'RsxRenderDevice.cpp.obj','screenshotmanager.cpp.obj','savegamedialog.cpp.obj','statemanagerimp.cpp.obj'}
    assert all(new[t]==u for t,u in old.items() if t not in targets)
    assert sorted(compiled['selected_consumers'])==sorted([new[t]['build'],t] for t in targets)
    m=read(native['source_manifest'],native['source_manifest_sha256'])
    prior_m=read(m['prior_source_manifest'],m['prior_source_manifest_sha256'])
    candidates={}; controls={}; expected_root=dict(base['retained_root_controls']); expected_engine=dict(base['engine_applied_copies'])
    for row in m['files']:
        before=watch(row['control'],row['control_sha256']); after=watch(row['candidate'],row['candidate_sha256'])
        assert transform(row['relative'],before.read_text())==after.read_text()
        destination=str((ROOT if row['relative'].startswith('platform/') else SOURCE)/row['relative'])
        if row['relative'].endswith('RsxRenderDevice.hpp'):
            assert row['control_sha256']==base['retained_root_controls'][destination]['sha256']
            assert row['control_sha256']=='0ae0b0049166a41014825b855b825f040f97091271765e0ed842779751799f16'
        elif row['relative'].endswith('savegamedialog.cpp'):
            previous=next(r for r in prior_m['files'] if r['relative']==row['relative'])
            prior_after=watch(previous['candidate'],previous['candidate_sha256']).read_text()
            start='        // Reset the image for the case'
            assert after.read_text()[after.read_text().index(start):]==prior_after[prior_after.index(start):]
            engine=read(base['source_identity'],base['source_identity_sha256'])
            assert row['control_sha256']==engine['files'][row['relative']]['production_sha256']
        else:
            previous=next(r for r in prior_m['files'] if r['relative']==row['relative'])
            assert row['candidate_sha256']==previous['candidate_sha256']
        candidates[destination]=after; controls[destination]=before
        (expected_root if row['relative'].startswith('platform/') else expected_engine)[destination]=dict(path=str(after),sha256=digest(after))
    for relative in ('renderer/SavePreview.hpp','renderer/SavePreviewMemory.hpp','osg/SavePreviewJpeg.hpp'):
        p=watch(ROOT/'platform/ps3'/relative); expected_root[str(p)]=dict(path=str(p),sha256=digest(p))
    assert native['retained_root_controls']==expected_root and native['engine_applied_copies']==expected_engine
    for key in ('source_identity','source_identity_sha256','retained_ui_header_manifest','retained_ui_header_manifest_sha256',
        'sdl_archive','sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key]==base[key],key
    overrides=compiled['restored_dependency_sources']
    changed=[]
    for target in targets:
        u=new[target]; pair=compiled['objects'][target]
        expected=old[target]['candidate_sha256'] if target in old else u['original_sha256']
        assert pair['control']['sha256']==expected
        command=old[target]['compile_command'] if target in old else rule(ENGINE,target)
        for role,row in pair.items():
            obj=watch(row['object'],row['sha256']); watch(str(obj)+'.d',row['dependency_file_sha256'])
            watch(str(obj)+'.preflight.d',row['preflight_dependency_file_sha256'])
            assert compiled_dependencies(obj)==compiled_dependencies(Path(str(obj)+'.preflight'))==set(row['dependency_sha256'])
            assert row['compile_command']==isolated_compile(command,obj)
            for p,h in row['dependency_sha256'].items():
                selected=(candidates if role=='candidate' else controls).get(p,overrides.get(p,{}).get('path',p))
                watch(selected,h)
        a,b=pair['control']['dependency_sha256'],pair['candidate']['dependency_sha256']
        assert pair['candidate']['added_dependencies']==sorted(set(b)-set(a))
        assert pair['candidate']['removed_dependencies']==sorted(set(a)-set(b))
        assert {p for p in a.keys()&b.keys() if a[p]!=b[p]}<=candidates.keys()
        assert pair['candidate']['sha256']==u['candidate_sha256']
        if pair['control']['sha256']!=pair['candidate']['sha256']: changed.append(target)
    assert sorted(changed)==sorted(compiled['changed_object_targets'])
    for u in new.values():
        obj=watch(u['candidate_object'],u['candidate_sha256']); watch(str(obj)+'.d',u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(u['dependency_paths'])
    command=list(base['link_command'])
    for t in targets:
        if new[t]['archive'] is None: replace_link_input(command,Path(old[t]['candidate_object']),Path(new[t]['candidate_object']))
    assert len(native['archives'])==len(base['archives'])==3
    for before,after in zip(base['archives'],native['archives']):
        assert before['original']==after['original'] and before['member_count']==after['member_count']
        assert after['ordered_members_verified'] and after['control_reproduced_exactly']
        assert after['control_sha256']==before['sha256']
        affected=[u for u in new.values() if u['archive']==after['original']]
        assert after['replaced_members']==sorted(Path(u['candidate_object']).name for u in affected)
        members=archive_members(watch(after['original']))
        for u in affected:
            assert [h for n,h in members if n==Path(u['original_object']).name]==[u['original_sha256']]
        changed_archive=any(u['target'] in targets for u in affected)
        assert after['baseline_reproduced_exactly']==(not changed_archive)
        assert (after['sha256']!=before['sha256'])==any(u['target'] in changed for u in affected)
        replace_link_input(command,Path(before['path']),Path(after['path']))
    directory=args.native.resolve().parent
    raw=watch(directory/'openmw-wp1392-v1-raw.elf',native['raw_sha256']); command[command.index('-o')+1]=str(raw)
    assert command==native['link_command']
    symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
    for suffix,key in (('mainSceneClearContext()::context','clear_context'),('nativeSavePreviewBinding()::binding','save_preview_binding')):
        found=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::'+suffix)]
        assert len(found)==1 and found[0].split()[1]!='U' and native['shared_'+key+'_verified']
        assert found==[native['shared_'+key+'_symbol']]
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    final=watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(s) for s in final.splitlines() if s.startswith('{') and 'import_count_total' in s]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restored=read(directory/'FULL-RESTORATION-RECHECK.json'); assert restored['passed'] and len(restored['files'])==39
    for path in (Path(__file__),ROOT/'tools/build_save_preview_wp1392.py',ROOT/'tools/derive_save_preview_link_wp1392.py',
        ROOT/'scripts/link-save-preview-wp1392.sh',ROOT/'reports/input/wp1392-link-tool-derivation-v2.json'): watch(path)
    result=dict(work_package='WP-1392',verification_passed=True,experimental_candidate=True,
        native_identity=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        rebuilt_game_objects=6,retained_game_objects=39,changed_game_objects=len(changed),controls_reproduced_exactly=True,
        retained_rsx_class_layout=True,shared_clear_context_verified=True,shared_save_preview_binding_verified=True,
        dependency_closure_verified=True,import_count=585,source_restored=True,
        eboot_sha256=digest(directory/'EBOOT.BIN'),linked_sha256=digest(directory/'openmw-wp1392-v1-linked.elf'),
        files_rehashed=len(checked),runtime_tested=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1392_NATIVE_AUDIT_PASS rebuilt=6 retained=39 files='+str(len(checked)),flush=True)

if __name__=='__main__': main()
