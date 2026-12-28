#!/usr/bin/env python3
"""Independently verify the map-save memory correction, retained image and PS3 link."""
import argparse
import json
from pathlib import Path
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile
from prepare_map_save_memory_wp1395 import ROOT, BASE, BASE_SHA, RELATIVE, digest, transform
from compile_map_save_memory_wp1395 import SOURCE, AUDIT, AUDIT_SHA, HOST_SHA
from check_map_save_memory_wp1395 import local_path
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); assert not args.output.exists()
    checked={}
    def watch(path,expected=None):
        p=local_path(str(path)).resolve(strict=True); h=checked.get(str(p)) or digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h; return p
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    prior=read(AUDIT,AUDIT_SHA)
    assert prior['verification_passed'] and prior['native_identity_sha256']==BASE_SHA
    for p,h in prior['checked_files_sha256'].items(): watch(p,h)
    native=read(args.native)
    compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    assert native['work_package']==compiled['work_package']=='WP-1395'
    assert native['baseline_sha256']==compiled['baseline_sha256']==BASE_SHA
    assert native['link_passed'] and native['shared_clear_context_verified']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,44)
    for report in (native,compiled):
        assert all(report[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
        assert not report['changed_inputs'] and not report['runtime_tested']
        for p,h in report['watched_input_sha256'].items(): watch(p,h)
        for p,h in report['protected_original_sha256'].items(): watch(p,h)
    assert native['units']==compiled['units'] and native['objects']==compiled['objects']
    old={u['target']:u for u in base['units']}; new={u['target']:u for u in native['units']}
    target='apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/globalmap.cpp.obj'
    assert len(old)==45 and len(new)==45 and set(new)==set(old)
    assert all(new[t]==u for t,u in old.items() if t!=target)
    assert set(compiled['objects'])=={target}
    assert compiled['selected_consumers']==[[str(ENGINE),target]]
    manifest=read(native['source_manifest'],native['source_manifest_sha256'])
    assert len(manifest['files'])==1
    manifest=manifest['files'][0]
    assert manifest['relative']==RELATIVE
    control=watch(manifest['control'],manifest['control_sha256'])
    candidate=watch(manifest['candidate'],manifest['candidate_sha256'])
    assert transform(control.read_text())==candidate.read_text()
    assert native['retained_root_controls']==base['retained_root_controls']
    expected=dict(base['engine_applied_copies'])
    expected[str(SOURCE/RELATIVE)]=dict(path=str(candidate),sha256=digest(candidate))
    assert native['engine_applied_copies']==expected
    host=read(native['host_result'],native['host_result_sha256'])
    assert native['host_result_sha256']==HOST_SHA
    assert all(host[k] for k in ('host_tests_passed','actual_save_method_bodies_tested',
        'asan_ubsan','real_osg_image_and_png','desktop_preprocessed_source_unchanged'))
    assert host['control_full_image_clone_bytes_per_preparation']==3297024
    assert host['candidate_full_image_clones_per_preparation']==0
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    unit=new[target]; pairs=compiled['objects'][target]
    assert pairs['control']['sha256']==old[target]['candidate_sha256']==compiled['control_shipped_object_sha256']
    assert unit['original_sha256']==compiled['control_archive_member_sha256']
    archive=watch(unit['archive']); original=watch(unit['original_object'],unit['original_sha256'])
    assert [h for n,h in archive_members(archive) if n==original.name]==[unit['original_sha256']]
    overrides=compiled['restored_dependency_sources']
    for role in ('control','candidate'):
        row=pairs[role]; obj=watch(row['object'],row['sha256'])
        watch(str(obj)+'.d',row['dependency_file_sha256'])
        assert compiled_dependencies(obj)==set(row['dependency_sha256'])
        if role=='candidate': assert set(row['dependency_sha256'])==set(unit['dependency_paths'])
        assert row['compile_command']==isolated_compile(rule(ENGINE,target),obj)
        for p,h in row['dependency_sha256'].items():
            expected_path=(candidate if role=='candidate' else control) if p==str(SOURCE/RELATIVE) else overrides.get(p,{}).get('path',p)
            watch(expected_path,h)
    a,b=pairs['control']['dependency_sha256'],pairs['candidate']['dependency_sha256']
    assert set(b)==set(a)
    assert {p for p,h in a.items() if b[p]!=h}=={str(SOURCE/RELATIVE)}
    assert pairs['candidate']['sha256']==unit['candidate_sha256']!=pairs['control']['sha256']
    for u in new.values():
        obj=watch(u['candidate_object'],u['candidate_sha256'])
        watch(str(obj)+'.d',u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(u['dependency_paths'])
        if str(SOURCE/RELATIVE) in u['dependency_paths']: assert u['target']==target
    for key in ('source_identity','source_identity_sha256','retained_ui_header_manifest','retained_ui_header_manifest_sha256',
                'sdl_archive','sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key]==base[key],key
    command=list(base['link_command'])
    assert len(base['archives'])==len(native['archives'])==3
    for before,after in zip(base['archives'],native['archives']):
        assert before['original']==after['original'] and before['member_count']==after['member_count']
        assert after['ordered_members_verified'] and after['control_reproduced_exactly']
        assert after['control_sha256']==before['sha256']
        assert after['replaced_members']==sorted(Path(u['candidate_object']).name for u in new.values() if u['archive']==after['original'])
        changed=after['original']==unit['archive']
        assert after['baseline_reproduced_exactly']==(not changed)
        assert (after['sha256']!=before['sha256'])==changed
        replace_link_input(command,Path(before['path']),Path(after['path']))
    directory=args.native.resolve().parent
    raw=watch(directory/'openmw-wp1395-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1]=str(raw)
    assert command==native['link_command']
    symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
    found=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::mainSceneClearContext()::context')]
    assert found==[native['shared_clear_context_symbol']] and found[0].split()[1]!='U'
    preview=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::nativeSavePreviewBinding()::binding')]
    assert native['shared_save_preview_binding_verified']
    assert preview==[native['shared_save_preview_binding_symbol']] and preview[0].split()[1]!='U'
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    final=watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(s) for s in final.splitlines() if s.startswith('{') and 'import_count_total' in s]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restored=read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files'])==39
    for path in (__file__,ROOT/'scripts/link-map-save-memory-wp1395.sh',ROOT/'tools/derive_map_save_native_wp1395.py',
                 ROOT/'tools/build_map_save_memory_wp1395.py',
                 ROOT/'reports/input/wp1395-native-tool-derivation-v1.json'): watch(path)
    result=dict(work_package='WP-1395',verification_passed=True,experimental_candidate=True,
        native_identity=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        rebuilt_game_objects=1,retained_game_objects=44,controls_reproduced_exactly=True,
        shared_clear_context_verified=True,shared_save_preview_binding_verified=True,dependency_closure_verified=True,import_count=585,source_restored=True,
        eboot_sha256=digest(directory/'EBOOT.BIN'),linked_sha256=digest(directory/'openmw-wp1395-v1-linked.elf'),
        files_rehashed=len(checked),runtime_tested=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        low_memory_map_restore_fixed=False,production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1395_NATIVE_AUDIT_PASS rebuilt=1 retained=44 files='+str(len(checked)),flush=True)


if __name__=='__main__': main()
