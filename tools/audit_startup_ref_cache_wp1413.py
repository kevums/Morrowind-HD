"""Audit the cell-load diagnostic consumer and preserve all retained PS3 rendering and save fixes."""
from contextlib import chdir
import difflib
import json
from pathlib import Path
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from check_map_save_memory_wp1395 import local_path
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile
from prepare_startup_ref_cache_wp1413 import BASE, BASE_SHA, SOURCE, TARGETS, AUDIT, AUDIT_SHA
from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_startup_ref_cache_wp1413 import transform
from reproduce_native_link_wp1316 import archive_members


def main():
    out=ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json'
    assert not out.exists()
    checked={}
    def watch(p,expected=None):
        p=local_path(str(p)).resolve(strict=True)
        h=checked.get(str(p)) or digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h
        return p
    def read(p,expected=None): return json.loads(watch(p,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    prior=read(AUDIT,AUDIT_SHA)
    assert prior['verification_passed'] and prior['native_identity_sha256']==BASE_SHA
    for p,h in prior['checked_files_sha256'].items(): watch(p,h)
    directory=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-nativepack-v1'
    native_path=directory/'candidate-identity.json'
    native=read(native_path)
    compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    control=read(compiled['control_result'],compiled['control_result_sha256'])
    assert native['baseline_sha256']==compiled['baseline_sha256']==BASE_SHA
    assert native['link_passed'] and not compiled['link_passed']
    assert control['all_controls_reproduced'] and control['inputs_unchanged'] and control['source_restored']
    for report in (native,compiled):
        assert all(report[k] for k in ('original_consumers_reproduced','all_consumers_compiled','inputs_unchanged','source_restored'))
        assert (report['rebuilt_game_objects'],report['retained_game_objects'])==(3,45)
        assert not report['runtime_tested'] and not report['changed_inputs']
        for p,h in report['watched_input_sha256'].items(): watch(p,h)
        for p,h in report['protected_original_sha256'].items(): watch(p,h)
    assert native['units']==compiled['units'] and native['objects']==compiled['objects']
    old={u['target']:u for u in base['units']}; new={u['target']:u for u in native['units']}
    assert set(new)-set(old)==set(TARGETS[1:]) and set(old)<set(new) and len(new)==48
    references={u['target']:u for u in control['units']}
    assert set(compiled['objects'])==set(TARGETS)
    assert all(new[t]==old[t] for t in new if t not in TARGETS)
    m=read(native['source_manifest'],native['source_manifest_sha256'])
    before={}; after={}; candidates={}; controls={}
    expected_engine=dict(base['engine_applied_copies'])
    expected_root=dict(base['retained_root_controls'])
    helper=watch(m['retained_helper'],m['helper_sha256'])
    watch(m['helper'],m['helper_sha256'])
    expected_root[m['helper']]=dict(path=str(helper),sha256=digest(helper))
    for row in m['files']:
        a=watch(row['control'],row['control_sha256']); b=watch(row['candidate'],row['candidate_sha256'])
        before[row['relative']]=a.read_text(); after[row['relative']]=b.read_text()
        engine=row['relative'].startswith(('apps/','components/'))
        p=str((SOURCE if engine else ROOT)/row['relative']); candidates[p]=b; controls[p]=a
        (expected_engine if engine else expected_root)[p]=dict(path=str(b),sha256=digest(b))
        assert row['control_sha256']==control['retained_source_copies'][row['relative']]['sha256']
    assert {p:transform(p,t) for p,t in before.items()}==after
    assert native['engine_applied_copies']==expected_engine
    assert native['retained_root_controls']==expected_root
    for t in TARGETS:
        pair=compiled['objects'][t]; u=new[t]
        assert pair['control']==control['objects'][t]
        assert pair['control']['sha256']==references[t]['candidate_sha256']
        assert pair['candidate']['sha256']==u['candidate_sha256']!=pair['control']['sha256']
        for role,row in pair.items():
            obj=watch(row['object'],row['sha256']); watch(str(obj)+'.d',row['dependency_file_sha256'])
            assert row['compile_command']==isolated_compile(references[t]['compile_command'],obj)
            assert compiled_dependencies(obj)==set(row['dependency_sha256'])
            if role=='candidate':
                watch(str(obj)+'.preflight.d',row['preflight_dependency_file_sha256'])
                assert compiled_dependencies(Path(str(obj)+'.preflight'))==set(row['dependency_sha256'])
            for p,h in row['dependency_sha256'].items():
                selected=(candidates if role=='candidate' else controls).get(p,
                    compiled['restored_dependency_sources'].get(p,{}).get('path',p))
                watch(selected,h)
        a=pair['control']['dependency_sha256']; b=pair['candidate']['dependency_sha256']
        assert pair['candidate']['added_dependencies']==sorted(set(b)-set(a))
        assert pair['candidate']['removed_dependencies']==sorted(set(a)-set(b))
        assert set(a)<=set(b) and m['helper'] in b
        assert all(p==m['helper'] or p.startswith('/home/kevums/.local/ps3dev-') for p in set(b)-set(a))
        assert {p for p in a.keys()&b.keys() if a[p]!=b[p]} <= candidates.keys()
    for u in new.values():
        obj=watch(u['candidate_object'],u['candidate_sha256'])
        watch(str(obj)+'.d',u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(u['dependency_paths'])
    host=read(native['host_result'],native['host_result_sha256'])
    assert all(host[k] for k in ('host_tests_passed','asan_ubsan','bounded_startup_cache',
        'cache_contract_tested','fallback_lookup_preserved','class_layout_unchanged','desktop_preprocessed_tokens_unchanged'))
    version=read(native['png14_host_result'],native['png14_host_result_sha256'])
    assert version['version_compatibility_passed'] and version['libpng_version']=='1.4.4'
    assert version['png_error_copy_bound_fixed'] and version['source_headers_match_ps3']
    for p,h in version['checked_files_sha256'].items(): watch(p,h)
    assert native['png_codec_result']==version['native_codec_result']
    assert native['png_codec_result_sha256']==version['native_codec_result_sha256']
    codec=read(native['png_codec_result'],native['png_codec_result_sha256'])
    assert all(codec[k] for k in ('control_reproduced','candidate_compiled','archive_verified','inputs_unchanged'))
    assert not codec['changed_inputs'] and not codec['source_modified_in_place']
    for p,h in codec['checked_files_sha256'].items(): watch(p,h)
    for key in ('source','control_source','candidate_source','patch','original_object','original_archive','candidate_archive'):
        watch(codec[key],codec[key+'_sha256'])
    assert codec['source_sha256']==codec['control_source_sha256']
    before_png=Path(codec['control_source']).read_text()
    after_png=Path(codec['candidate_source']).read_text()
    assert Path(codec['patch']).read_text()==''.join(difflib.unified_diff(
        before_png.splitlines(True),after_png.splitlines(True),fromfile='a/pngerror.c',tofile='b/pngerror.c'))
    old_png=codec['objects']['control']; new_png=codec['objects']['candidate']
    assert old_png['sha256']==codec['original_object_sha256']!=new_png['sha256']
    for row in (old_png,new_png):
        obj=watch(row['object'],row['sha256'])
        watch(str(obj)+'.d',row['dependency_file_sha256'])
        with chdir(Path(codec['original_object']).parent):
            assert compiled_dependencies(obj)==set(row['dependency_sha256'])
        for p,h in row['dependency_sha256'].items(): watch(p,h)
    assert set(new_png['dependency_sha256'])-set(old_png['dependency_sha256'])=={codec['candidate_source']}
    assert set(old_png['dependency_sha256'])-set(new_png['dependency_sha256'])=={codec['source']}
    for p,h in old_png['dependency_sha256'].items():
        if p!=codec['source']: assert new_png['dependency_sha256'][p]==h
    codec_members=archive_members(Path(codec['original_archive']))
    assert len(codec_members)==codec['retained_members']+1==15
    assert [h for n,h in codec_members if n==codec['replaced_member']]==[old_png['sha256']]
    assert archive_members(Path(codec['candidate_archive']))==[
        (n,new_png['sha256'] if n==codec['replaced_member'] else h) for n,h in codec_members]
    assert native['png_archive']==codec['candidate_archive']
    assert native['png_archive_sha256']==codec['candidate_archive_sha256']
    assert native['png_original_link_path']==codec['original_link_path'] and native['png_error_copy_bound_fixed']
    for key in ('source_identity','source_identity_sha256','retained_ui_header_manifest','retained_ui_header_manifest_sha256',
        'sdl_archive','sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key]==base[key],key
    command=list(base['link_command'])
    assert codec['candidate_archive'] in command and codec['original_link_path'] not in command
    assert native['png_archive_sha256']==base['png_archive_sha256']
    assert len(native['archives'])==len(base['archives'])==3
    for a,b in zip(base['archives'],native['archives']):
        assert a['original']==b['original'] and a['member_count']==b['member_count']
        assert b['ordered_members_verified'] and b['control_reproduced_exactly'] and b['control_sha256']==a['sha256']
        units=[u for u in new.values() if u['archive']==b['original']]
        members=archive_members(watch(b['original']))
        for u in units:
            assert members.count((Path(u['original_object']).name,u['original_sha256']))==1
            assert next(h for n,h in members if n==Path(u['original_object']).name)==u['original_sha256']
        changed=any(u['target'] in TARGETS for u in units)
        assert b['replaced_members']==sorted(Path(u['candidate_object']).name for u in units)
        assert b['baseline_reproduced_exactly']==(not changed) and (b['sha256']!=a['sha256'])==changed
        replace_link_input(command,Path(a['path']),Path(b['path']))
    raw=watch(directory/'openmw-wp1413-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1]=str(raw)
    assert command==native['link_command']
    symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
    for suffix,key in (('mainSceneClearContext()::context','clear_context'),('nativeSavePreviewBinding()::binding','save_preview_binding')):
        found=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::'+suffix)]
        assert len(found)==1 and found[0].split()[1]!='U' and native['shared_'+key+'_verified']
        assert found==[native['shared_'+key+'_symbol']]
    shared=[s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::Diagnostic::startupScriptTrace()::trace']
    assert len(shared)==1 and shared[0].split()[1]!='U'
    assert native['shared_startup_trace_verified'] and shared[0]==native['shared_startup_trace_symbol']
    for t in TARGETS[1:]:
        added=references[t]
        assert added['original_unmodified_archive_consumer']
        assert added['original_sha256']==added['candidate_sha256']
        assert archive_members(watch(added['archive'])).count((Path(added['original_object']).name,added['original_sha256']))==1
    caches=[s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::World::startupReferenceCache()::cache']
    assert len(caches)==1 and caches[0].split()[1]!='U' and native['shared_reference_cache_verified']
    assert caches[0]==native['shared_reference_cache_symbol']
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    final=watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restored=read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files'])==39
    for p in (Path(__file__),ROOT/'tools/derive_startup_ref_cache_tools_wp1413.py',ROOT/'tools/build_startup_ref_cache_wp1413.py',
              ROOT/'reports/input/wp1413-native-tool-derivation-v1.json',ROOT/'scripts/link-startup-ref-cache-wp1413.sh'):
        watch(p)
    result=dict(work_package='WP-1413',verification_passed=True,experimental_candidate=True,
        native_identity=str(native_path),native_identity_sha256=digest(native_path),controls_reproduced_exactly=True,
        rebuilt_game_objects=3,retained_game_objects=45,source_restored=True,dependency_closure_verified=True,
        actual_trace_writer_host_tested=True,libpng14_host_tests_passed=True,
        png_error_copy_bound_fixed=True,png_archive_members_verified=15,png_control_reproduced_exactly=True,
        bounded_startup_diagnostics=True,cell_load_diagnostics_retained=True,shared_startup_trace_verified=True,shared_reference_cache_verified=True,import_count=585,files_rehashed=len(checked),
        eboot_sha256=digest(directory/'EBOOT.BIN'),linked_sha256=digest(directory/'openmw-wp1413-v1-linked.elf'),
        runtime_tested=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        hardware_package_promoted=False,production_baseline_promoted=False,checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1413_NATIVE_AUDIT_PASS files='+str(len(checked)),flush=True)


if __name__=='__main__': main()
