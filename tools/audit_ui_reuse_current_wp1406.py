#!/usr/bin/env python3
"""Independently verify the UI reuse native build, dependency closure and retained code."""
import argparse
import json
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile
from prepare_ui_reuse_current_wp1406 import BASE, BASE_SHA, ROOT, AUDIT, AUDIT_SHA, digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); assert not args.output.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True)
        value=checked.get(str(path))
        if value is None: value=digest(path)
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value; return path
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    prior=read(AUDIT,AUDIT_SHA)
    assert prior['verification_passed'] and prior['native_identity_sha256']==BASE_SHA
    for p,h in prior['checked_files_sha256'].items(): watch(p,h)
    native=read(args.native)
    compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    review_path=ROOT/'reports/renderer/wp1406-ui-reuse-current-review-v1.json'
    review=read(review_path,'0814e7183d6212c0d9451ab744290ca83340fa29e809492cdd8830bffb060aed')
    assert review['verification_passed'] and review['baseline_sha256']==BASE_SHA
    for p,h in review['checked_files_sha256'].items(): watch(p,h)
    assert review['compiler_result_sha256']==native['compiler_result_sha256']

    assert native['work_package']==compiled['work_package']=='WP-1406'
    assert native['baseline_sha256']==compiled['baseline_sha256']==BASE_SHA
    assert native['link_passed'] and not native['runtime_tested']
    assert native['rebuilt_game_objects']==4 and native['retained_game_objects']==41
    for report in (native,compiled):
        assert all(report[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
        assert not report['changed_inputs'] and not report['hardware_freeze_resolved']
        for p,h in report['watched_input_sha256'].items(): watch(p,h)
        for p,h in report['protected_original_sha256'].items(): watch(p,h)
    assert native['units']==compiled['units'] and native['objects']==compiled['objects']
    old={u['target']:u for u in base['units']}; current={u['target']:u for u in native['units']}
    targets=set(compiled['objects'])
    assert len(targets)==4 and len(current)==45 and current.keys()==old.keys()
    assert all(current[t]==old[t] for t in current if t not in targets)
    assert sorted(native['selected_consumers'])==sorted([[current[t]['build'],t] for t in targets])
    manifest=read(native['source_manifest'],native['source_manifest_sha256'])
    changed={str((ROOT/r['relative']).resolve()):r for r in manifest['files']}
    assert len(changed)==3
    for row in changed.values():
        for role in ('control','candidate'): watch(row[role],row[role+'_sha256'])
    host=read(native['host_result'],native['host_result_sha256'])
    assert host['source_manifest_sha256']==native['source_manifest_sha256']
    assert all(host[k] for k in ('asan_ubsan_passed','actual_submit_ui','actual_surface_invalidation',
        'all_non_program_commands_identical','program_state_at_every_draw_identical'))
    controls={p:watch(r['path'],r['sha256']) for p,r in compiled['retained_root_controls'].items()}
    applied={p:watch(r['path'],r['sha256']) for p,r in native['engine_applied_copies'].items()}
    engine_identity=read(base['source_identity'],base['source_identity_sha256'])
    engine_controls={str((Path(engine_identity['source_root'])/name).resolve()):
        watch(row['production'],row['production_sha256'])
        for name,row in engine_identity['files'].items()}
    changes={}
    for target in sorted(targets):
        variants=compiled['objects'][target]
        for variant,row in variants.items():
            obj=watch(row['object'],row['sha256']); watch(str(obj)+'.d',row['dependency_file_sha256'])
            assert compiled_dependencies(obj)==set(row['dependency_sha256'])==set(old[target]['dependency_paths'])
            assert row['compile_command']==isolated_compile(old[target]['compile_command'],obj)
            # Rehash immutable reconstruction copies for transactionally restored
            # sources, and the actual files for all unchanged dependencies.
            for p,h in row['dependency_sha256'].items():
                if variant=='candidate' and p in changed: watch(changed[p]['candidate'],h)
                elif p in controls: watch(controls[p],h)
                elif p in applied: watch(applied[p],h)
                elif p in engine_controls: watch(engine_controls[p],h)
                else: watch(p,h)
            if variant=='control': assert row['sha256']==old[target]['candidate_sha256']
            else:
                differences={p for p,h in row['dependency_sha256'].items() if h!=variants['control']['dependency_sha256'][p]}
                assert differences==set(changed).intersection(row['dependency_sha256'])
                assert current[target]['candidate_sha256']==row['sha256'] and current[target]['candidate_object']==row['object']
                changes[target]=sorted(differences)
    for unit in current.values():
        obj=watch(unit['candidate_object'],unit['candidate_sha256'])
        watch(str(obj)+'.d',unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(unit['dependency_paths'])
    for key in ('source_identity','source_identity_sha256','engine_applied_copies',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256','sdl_archive',
        'sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key]==base[key]
    expected_controls=dict(controls)
    for p,row in changed.items(): expected_controls[p]=Path(row['candidate'])
    assert {p:Path(row['path']) for p,row in native['retained_root_controls'].items()}==expected_controls
    for p,row in native['retained_root_controls'].items(): watch(row['path'],row['sha256'])
    for key in ('png14_host_result','png14_host_result_sha256','png_codec_result','png_codec_result_sha256',
        'png_archive','png_archive_sha256','png_original_link_path','png_error_copy_bound_fixed'):
        assert native[key]==base[key],key
    watch(native['png_archive'],native['png_archive_sha256'])
    assert native['png_archive'] in native['link_command'] and native['png_original_link_path'] not in native['link_command']
    command=list(base['link_command'])
    assert len(native['archives'])==len(base['archives'])==3
    for before,after in zip(base['archives'],native['archives']):
        assert before['original']==after['original'] and after['ordered_members_verified']
        assert after['control_reproduced_exactly'] and after['control_sha256']==before['sha256']
        assert before['member_count']==after['member_count'] and before['replaced_members']==after['replaced_members']
        unchanged=all(current[t]['archive']!=after['original'] for t in targets)
        assert after['baseline_reproduced_exactly']==unchanged
        if unchanged: assert before['sha256']==after['sha256']
        replace_link_input(command,Path(before['path']),Path(after['path']))
    for target in targets:
        if current[target]['archive'] is None:
            replace_link_input(command,Path(old[target]['candidate_object']),Path(current[target]['candidate_object']))
    directory=args.native.resolve().parent
    raw=watch(directory/'openmw-wp1406-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1]=str(raw)
    assert command==native['link_command']
    raw_bytes=raw.read_bytes()
    for name in ('w1372_rsx_wait_trace','w1374_gpu_progress','w1375_new_game_trace','w1402_cell_load_trace'):
        assert ('/dev_hdd0/tmp/openmw_ps3_'+name+'.txt').encode()+b'\0' in raw_bytes
    symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
    for suffix,key in (('mainSceneClearContext()::context','clear_context'),('nativeSavePreviewBinding()::binding','save_preview_binding')):
        found=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::'+suffix)]
        assert len(found)==1 and found[0].split()[1]!='U' and native['shared_'+key+'_verified']
        assert found==[native['shared_'+key+'_symbol']]

    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    final=watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restoration=read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restoration['passed'] and len(restoration['files'])==39
    watch(ROOT/'scripts/link-ui-reuse-current-wp1406.sh'); watch(__file__)
    result=dict(work_package='WP-1406',verification_passed=True,native_identity=str(args.native.resolve()),
        native_identity_sha256=digest(args.native),rebuilt_game_objects=4,retained_game_objects=41,
        control_objects_reproduced=4,changed_dependencies=changes,import_count=585,source_restored=True,
        eboot_sha256=digest(directory/'EBOOT.BIN'),files_rehashed=len(checked),
        linked_sha256=digest(directory/'openmw-wp1406-v1-linked.elf'),
        retained_composition_order=True,cell_load_diagnostics_retained=True,png_error_copy_bound_fixed=True,
        physical_ps3_evidence=False,hardware_freeze_resolved=False,runtime_tested=False,
        production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('WP1406_NATIVE_AUDIT_PASS rebuilt=4 retained=41 files='+str(len(checked)),flush=True)


if __name__=='__main__': main()
